using UnityEngine;

namespace QuestMarkerApp.Core
{
    /// <summary>
    /// Refresh rate and fixed foveated rendering, chosen in Μενού › Ρυθμίσεις so they can be
    /// compared on the headset without a rebuild. 90 Hz is smoother for passthrough overlays
    /// and stick walking, but if the app cannot hold it the judder is worse than a steady 72.
    /// Foveation defaults to medium (dynamic: the runtime lowers it while the GPU is idle).
    /// A heavy model drops the requested rate to 72 and the eye buffer from 1.3 to 1.15 until
    /// it unloads. Measure with OVR Metrics Tool.
    /// </summary>
    public class DisplayPerformance : MonoBehaviour
    {
        public static readonly float[] Rates = { 72f, 90f };
        private static readonly string[] FoveationNamesEl = { "Ανενεργό", "Χαμηλό", "Μεσαίο", "Υψηλό" };
        private static readonly string[] FoveationNamesEn = { "Off", "Low", "Medium", "High" };
        /// <summary>Display names in the interface language; the index is the saved level.</summary>
        public static string[] FoveationNames => L.En ? FoveationNamesEn : FoveationNamesEl;

        private const string RateKey = "ui.refreshHz";
        private const string FoveationKey = "ui.foveation";

        /// <summary>Requested refresh rate in Hz (72 or 90).</summary>
        public static float RefreshRate
        {
            get => PlayerPrefs.GetFloat(RateKey, 90f); // ~5 ms GPU leaves room in 11.1 ms
            set { PlayerPrefs.SetFloat(RateKey, value); Prefs.Save(); }
        }

        /// <summary>0 off, 1 low, 2 medium, 3 high (dynamic: the runtime lowers it while the GPU is idle).</summary>
        public static int Foveation
        {
            get => Mathf.Clamp(PlayerPrefs.GetInt(FoveationKey, 2), 0, FoveationNames.Length - 1);
            set { PlayerPrefs.SetInt(FoveationKey, Mathf.Clamp(value, 0, FoveationNames.Length - 1)); Prefs.Save(); }
        }

        /// <summary>The rate the display actually runs at (0 when unknown, e.g. in the editor).</summary>
        public static float ActualRate
        {
            get
            {
#if !MOBILE_PREVIEW
                return OVRManager.display != null ? OVRManager.display.displayFrequency : 0f;
#else
                return 0f;
#endif
            }
        }

        public static bool IsAvailable(float hz)
        {
#if !MOBILE_PREVIEW
            float[] available = OVRManager.display != null ? OVRManager.display.displayFrequenciesAvailable : null;
            if (available == null) return false;
            foreach (float f in available)
                if (Mathf.Abs(f - hz) < 0.5f) return true;
#endif
            return false;
        }

        /// <summary>Next rate this headset supports, wrapping round (72 → 90 → 72).</summary>
        public static float NextRate(float current)
        {
            int start = 0;
            for (int i = 0; i < Rates.Length; i++)
                if (Mathf.Abs(Rates[i] - current) < 0.5f) start = i;
            for (int step = 1; step <= Rates.Length; step++)
            {
                float candidate = Rates[(start + step) % Rates.Length];
                if (IsAvailable(candidate)) return candidate;
            }
            return current;
        }

        /// <summary>
        /// Eye buffer over the default when the scene is light. At 1.0 the photogrammetry
        /// texture and the icon edges broke into pixels with every slight head movement.
        /// </summary>
        private const float EyeSharp = 1.3f;
        /// <summary>Eye buffer while a heavy model is up. 1.15 keeps the centre sharp; foveation covers the edge.</summary>
        private const float EyeHeavy = 1.15f;
        /// <summary>Triangles at which the model is heavy on its own, opaque or not.</summary>
        // Measured 9/12 at 90 Hz (OVR Metrics Tool): 500k keeps 90 fps, GPU p95 8 ms of 11.1; 1M passes the frame.
        private const int HeavyTriangles = 500_000;
        /// <summary>A see-through mesh overdraws the whole building, so the bar is lower.</summary>
        private const int HeavyTransparentTriangles = 50_000;

        private static int loadedTriangles;
        private static bool loadedTransparent;
        private static float appliedEye = -1f;

        /// <summary>
        /// For the performance experiment only (PerfLog): the heavy-model cut is off, so the
        /// thresholds above can themselves be measured. Not saved; off at every start.
        /// </summary>
        public static bool AutoReduceOff
        {
            get => autoReduceOff;
            set
            {
                if (autoReduceOff == value) return;
                autoReduceOff = value;
                ApplyEye();
            }
        }
        private static bool autoReduceOff;

        /// <summary>True while the loaded model is large enough to force 72 Hz and the smaller eye buffer.</summary>
        public static bool HeavyLoad => !autoReduceOff && (
            loadedTriangles >= HeavyTriangles
            || (loadedTransparent && loadedTriangles >= HeavyTransparentTriangles));

        /// <summary>Called when a model finishes loading, unloads, or its opacity crosses opaque.</summary>
        public static void NotifyModel(int triangles, bool transparent)
        {
            loadedTriangles = Mathf.Max(0, triangles);
            loadedTransparent = transparent && triangles > 0;
            ApplyEye();
        }

        /// <summary>The rate to ask the runtime for: the menu choice, capped at 72 while <see cref="HeavyLoad"/>.</summary>
        public static float AppliedRate => HeavyLoad ? Mathf.Min(RefreshRate, 72f) : RefreshRate;

        private static void ApplyEye()
        {
            float eye = HeavyLoad ? EyeHeavy : EyeSharp;
            if (Mathf.Abs(appliedEye - eye) < 0.001f) return;
            appliedEye = eye;
            UnityEngine.XR.XRSettings.eyeTextureResolutionScale = eye;
            Debug.Log($"[Display] Eye resolution x{eye}" + (HeavyLoad ? " (heavy model)" : ""));
        }

        private float nextCheck;

        private void Start() => ApplyEye();

        private void Update()
        {
#if !MOBILE_PREVIEW
            // Re-asserted periodically like BoundaryControl: the runtime can drop the request
            // across a pause/resume, and a menu change lands within a second.
            if (Time.unscaledTime < nextCheck) return;
            nextCheck = Time.unscaledTime + 1f;

            OVRDisplay display = OVRManager.display;
            float rate = AppliedRate;
            if (display != null && IsAvailable(rate) && Mathf.Abs(display.displayFrequency - rate) > 0.5f)
            {
                display.displayFrequency = rate;
                Debug.Log($"[Display] Refresh rate requested: {rate} Hz");
            }

            if (OVRManager.fixedFoveatedRenderingSupported)
            {
                var level = (OVRManager.FoveatedRenderingLevel)Foveation;
                if (OVRManager.foveatedRenderingLevel != level)
                {
                    OVRManager.foveatedRenderingLevel = level;
                    OVRManager.useDynamicFoveatedRendering = level != OVRManager.FoveatedRenderingLevel.Off;
                    Debug.Log($"[Display] Foveation: {level}");
                }
            }
#endif
        }
    }
}
