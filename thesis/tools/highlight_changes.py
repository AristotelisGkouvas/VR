import sys, re, pdfplumber
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DictionaryObject, NameObject, ArrayObject, FloatObject, TextStringObject, NumberObject
src, out = sys.argv[1], sys.argv[2]
snips = [
 ("Για να γίνει αυτό, το γεωαναφερμένο έργο ευθυγραμμίζεται με τον χώρο της συσκευής από λίγα σημεία ελέγχου: ο χρήστης ακουμπά σημεία παρακολούθησης που γνωρίζει ή κοιτάζει τυπωμένους κωδικούς QR.", "Χωρίστηκε η μεγάλη πρόταση: πρώτα πώς ευθυγραμμίζει ο χρήστης"),
 ("Η ευθυγράμμιση υπολογίζεται με κλειστή λύση ελαχίστων τετραγώνων και μια πρόβλεψη σφάλματος δείχνει στον χρήστη ποιο σημείο να προσθέσει για μεγαλύτερη ακρίβεια.", "…και μετά πώς υπολογίζεται και τι δείχνει η πρόβλεψη σφάλματος"),
 ("Με spatial anchors, δηλαδή σημεία του χώρου που η συσκευή αποθηκεύει και αναγνωρίζει ξανά, η ευθυγράμμιση διατηρείται από επίσκεψη σε επίσκεψη.", "Ξαναγράφτηκε· το «χωρίς σύνδεση» μένει μόνο στην επόμενη πρόταση"),
 ("οι αποστάσεις ανάμεσα σε κωδικούς QR διέφεραν έως", "Πιο καθαρή διατύπωση"),
 ("από τις μετρήσεις γεωδαιτικού σταθμού", "Πιο καθαρή διατύπωση"),
 ("To do this, the georeferenced project is aligned with the headset", "Same split as the Greek"),
 ("the user touches monitoring points they know or looks at printed QR codes.", "Same split as the Greek"),
 ("The alignment is computed with a closed", "Same split as the Greek"),
 ("an error prediction tells the user which point to add for higher accuracy.", "Same split as the Greek"),
 ("With spatial anchors, points in space that the headset stores and recognises again, the alignment is kept from one visit to the next.", "Rewritten like the Greek"),
 ("distances between QR codes differed by up to 2.9 cm from total station measurements", "Clearer wording"),
 ("Με την επαυξημένη και τη μικτή πραγματικότητα (AR/MR) η πληροφορία μπορεί να εμφανίζεται πάνω στο σημείο που αφορά, μέσα στο οπτικό πεδίο του χρήστη", "Πριν: «προσφέρουν μια άμεση απάντηση στο πρόβλημα: να εμφανίζεται…»"),
 ("λύνουν σε μεγάλο βαθμό τα δύο πρώτα εμπόδια.", "Πριν: «αλλάζουν την εικόνα»"),
 ("Ανοιχτά μένουν τα ερωτήματα πόσο ακριβής μπορεί να είναι η ευθυγράμμιση με απλά μέσα, πόσο σταθερή μένει, αν η συσκευή αντέχει τα δεδομένα και τα μοντέλα ενός πραγματικού έργου και αν η εφαρμογή βοηθά τον χρήστη στην επιθεώρηση.", "Πριν: «τρία ερωτήματα» ενώ τα ΕΕ είναι τέσσερα· έφυγε και το «πραγματικά»"),
 ("αναπτύσσοντας ένα σύστημα", "Πριν: «ένα πλήρες σύστημα»"),
 ("Σχεδίαση και υλοποίηση ενός συστήματος στο οποίο", "Πριν: «ενός πλήρους συστήματος,»"),
 ("είναι το πλαίσιο μέσα στο οποίο διαβάζονται οι μετρήσεις.", "Πριν: «δεν είναι ο κύριος σκοπός, αλλά το πλαίσιο…»"),
 ("εξαρτάται τόσο από την ευθυγράμμιση όσο και από την αντίληψη του χρήστη.", "Πριν: «δεν είναι μόνο θέμα της ευθυγράμμισης, αλλά και της αντίληψης»"),
]
def rx(s):
    parts=[]
    for ch in s:
        if ch==' ': parts.append(r'\s*')
        else: parts.append(re.escape(ch)+r'(?:-\s*)?')
    return ''.join(parts)
r=PdfReader(src); w=PdfWriter(); w.append(r)
found={i:False for i in range(len(snips))}
with pdfplumber.open(src) as pdf:
    for pi,pg in enumerate(pdf.pages):
        H=float(pg.height)
        for si,(s,note) in enumerate(snips):
            if found[si]: continue
            ms=pg.search(rx(s), regex=True, return_chars=True)
            if not ms: continue
            m=ms[0]; found[si]=True
            lines={}
            for c in m['chars']:
                key=round(c['top']/3)
                L=lines.setdefault(key,[c['x0'],c['top'],c['x1'],c['bottom']])
                L[0]=min(L[0],c['x0']);L[1]=min(L[1],c['top']);L[2]=max(L[2],c['x1']);L[3]=max(L[3],c['bottom'])
            quads=[];xs0=[];ys0=[];xs1=[];ys1=[]
            for x0,t,x1,b in lines.values():
                y0,y1=H-b-1,H-t+1
                quads+= [x0,y1,x1,y1,x0,y0,x1,y0]
                xs0.append(x0);xs1.append(x1);ys0.append(y0);ys1.append(y1)
            a=DictionaryObject({
              NameObject('/Type'):NameObject('/Annot'),NameObject('/Subtype'):NameObject('/Highlight'),
              NameObject('/Rect'):ArrayObject([FloatObject(min(xs0)),FloatObject(min(ys0)),FloatObject(max(xs1)),FloatObject(max(ys1))]),
              NameObject('/QuadPoints'):ArrayObject([FloatObject(v) for v in quads]),
              NameObject('/C'):ArrayObject([FloatObject(1),FloatObject(0.92),FloatObject(0.2)]),
              NameObject('/Contents'):TextStringObject(note),NameObject('/T'):TextStringObject('Claude'),
              NameObject('/F'):NumberObject(4)})
            w.add_annotation(page_number=pi, annotation=a)
w.write(out)
for i,(s,_) in enumerate(snips):
    if not found[i]: print("NOT FOUND:",s[:60])
print("done",sum(found.values()),"/",len(snips))
