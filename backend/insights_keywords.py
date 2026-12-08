"""Extract approved anatomy topics from questions without saving raw text."""

import re

# Fixed vocabulary: only these approved topic labels can appear in analytics.
#
# HOW TO EDIT: one topic per line, written as   label: other word | another word
# The label itself always counts, so only add extra spellings after the colon (plurals, short names,
# adjectives). Keep every alias unique across the whole list. Lines starting with # are comments.
# Use only letters, numbers and spaces in an alias (no hyphens or apostrophes). Add anatomy words
# only: never a person's name. A topic is shown in Insights after INSIGHTS_KEYWORD_MIN_COUNT mentions.
_TERM_LINES = """
# ---- Upper limb: muscles ----
biceps brachii: biceps
triceps brachii: triceps
brachialis
coracobrachialis
deltoid
trapezius
latissimus dorsi
pectoralis major
pectoralis minor
serratus anterior
rhomboids: rhomboid major | rhomboid minor | rhomboid
levator scapulae
teres major
teres minor
supraspinatus
infraspinatus
subscapularis
rotator cuff
subclavius
flexor carpi radialis
flexor carpi ulnaris
palmaris longus
flexor digitorum superficialis
flexor digitorum profundus
flexor pollicis longus
pronator teres
pronator quadratus
brachioradialis
extensor carpi radialis longus
extensor carpi radialis brevis
extensor digitorum
extensor carpi ulnaris
extensor indicis
supinator
abductor pollicis longus
extensor pollicis longus
extensor pollicis brevis
anconeus
thenar muscles: thenar eminence
hypothenar muscles: hypothenar eminence
lumbricals: lumbrical
interossei: interosseous muscles | dorsal interossei | palmar interossei
# ---- Upper limb: nerves ----
brachial plexus
musculocutaneous nerve
median nerve
ulnar nerve
radial nerve
axillary nerve
long thoracic nerve
thoracodorsal nerve
suprascapular nerve
dorsal scapular nerve
anterior interosseous nerve
posterior interosseous nerve
medial cutaneous nerve of the forearm
# ---- Upper limb: vessels ----
axillary artery
brachial artery
radial artery
ulnar artery
subclavian artery
subclavian vein
cephalic vein
basilic vein
median cubital vein
deep brachial artery: profunda brachii artery
superficial palmar arch
deep palmar arch
# ---- Upper limb: bones, joints and spaces ----
clavicle: collarbone
scapula: shoulder blade
humerus
radius
ulna
carpal bones: carpals | scaphoid | lunate | triquetrum | pisiform | trapezium | trapezoid | capitate | hamate
metacarpals: metacarpal
phalanges of the hand: hand phalanges
shoulder joint: glenohumeral joint
acromioclavicular joint
sternoclavicular joint
elbow joint
wrist joint
glenoid cavity: glenoid
olecranon
carpal tunnel
cubital fossa
axilla: armpit
flexor retinaculum
extensor retinaculum
palmar aponeurosis
anatomical snuffbox
# ---- Lower limb: muscles ----
gluteus maximus
gluteus medius
gluteus minimus
tensor fasciae latae
piriformis
obturator internus
obturator externus
gemelli: superior gemellus | inferior gemellus
quadratus femoris
iliopsoas: psoas major | psoas | iliacus
sartorius
quadriceps
rectus femoris
vastus lateralis
vastus medialis
vastus intermedius
adductor longus
adductor brevis
adductor magnus
gracilis
pectineus
hamstrings
biceps femoris
semitendinosus
semimembranosus
gastrocnemius
soleus
plantaris
popliteus
tibialis anterior
tibialis posterior
extensor digitorum longus
extensor hallucis longus
fibularis longus: peroneus longus
fibularis brevis: peroneus brevis
flexor digitorum longus
flexor hallucis longus
calcaneal tendon: achilles tendon
iliotibial tract: iliotibial band | it band
# ---- Lower limb: nerves ----
sciatic nerve
femoral nerve
obturator nerve
tibial nerve
common fibular nerve: common peroneal nerve
superficial fibular nerve: superficial peroneal nerve
deep fibular nerve: deep peroneal nerve
superior gluteal nerve
inferior gluteal nerve
saphenous nerve
lateral femoral cutaneous nerve
sural nerve
# ---- Lower limb: vessels ----
femoral artery
femoral vein
deep femoral artery: profunda femoris artery
great saphenous vein: long saphenous vein
small saphenous vein: short saphenous vein
popliteal artery
popliteal vein
anterior tibial artery
posterior tibial artery
fibular artery: peroneal artery
dorsalis pedis artery
medial circumflex femoral artery
lateral circumflex femoral artery
# ---- Lower limb: bones, joints and spaces ----
femur
patella: kneecap
tibia
fibula
hip bone: os coxae | innominate bone
ilium
ischium
pubis
acetabulum
hip joint
knee joint
ankle joint
talus
calcaneus
tarsal bones: tarsals
metatarsals: metatarsal
medial meniscus
lateral meniscus
anterior cruciate ligament: acl
posterior cruciate ligament: pcl
medial collateral ligament: mcl
lateral collateral ligament: lcl
plantar fascia: plantar aponeurosis
arches of the foot: foot arches
femoral triangle
adductor canal
popliteal fossa
femoral sheath
inguinal ligament
# ---- Thorax ----
heart
pericardium
right atrium
left atrium
right ventricle
left ventricle
aorta: aortic arch | ascending aorta | descending aorta | thoracic aorta
aortic valve
mitral valve: bicuspid valve
tricuspid valve
pulmonary valve
pulmonary artery: pulmonary arteries | pulmonary trunk
pulmonary vein: pulmonary veins
coronary arteries: coronary artery
coronary sinus
superior vena cava: svc
inferior vena cava: ivc
brachiocephalic trunk: brachiocephalic artery
brachiocephalic vein
internal thoracic artery
lungs: lung
pleura: pleural cavity
bronchi: bronchus | main bronchus
trachea
diaphragm
esophagus: oesophagus
thoracic duct
azygos vein
vagus nerve
phrenic nerve
sympathetic trunk
intercostal muscles: intercostal muscle
intercostal nerves: intercostal nerve
intercostal arteries: intercostal artery
ribs: rib
sternum: breastbone
costal cartilage: costal cartilages
thoracic cage: rib cage
mediastinum
thymus
mammary gland: breast
# ---- Abdomen ----
abdomen: abdominal | abdominal wall | abdominal cavity
peritoneum: peritoneal cavity
greater omentum
lesser omentum
mesentery
lesser sac: omental bursa
epiploic foramen: omental foramen
stomach
duodenum
jejunum
ileum
small intestine
large intestine: colon | ascending colon | transverse colon | descending colon | sigmoid colon
cecum: caecum
appendix: vermiform appendix
liver
gallbladder
bile duct: common bile duct
pancreas
spleen
kidney: kidneys | renal
ureter: ureters
adrenal gland: suprarenal gland
celiac trunk: celiac artery
superior mesenteric artery
inferior mesenteric artery
renal artery
renal vein
hepatic portal vein: portal vein
hepatic artery
splenic artery
abdominal aorta
rectus abdominis
external oblique: external abdominal oblique
internal oblique: internal abdominal oblique
transversus abdominis
linea alba
rectus sheath
inguinal canal
inguinal hernia
superficial inguinal ring
deep inguinal ring
quadratus lumborum
lumbar plexus
hepatorenal recess: hepatorenal pouch
falciform ligament
# ---- Pelvis and perineum ----
pelvis: pelvic cavity
pelvic floor: levator ani
urinary bladder: bladder
urethra
uterus
ovary: ovaries
uterine tube: fallopian tube
vagina
broad ligament
prostate
seminal vesicle: seminal vesicles
vas deferens: ductus deferens
testis: testes | testicle
penis
scrotum
spermatic cord
perineum
perineal body
ischioanal fossa: ischiorectal fossa
anal canal
rectum
external anal sphincter
internal iliac artery
internal pudendal artery
pudendal nerve
pudendal canal
sacrum
coccyx: tailbone
sacroiliac joint
pubic symphysis
sacral plexus
# ---- Head and neck ----
skull
cranium
mandible: jaw bone
maxilla
temporal bone
sphenoid bone
ethmoid bone
frontal bone
parietal bone
occipital bone
zygomatic bone
hyoid bone
orbit: orbital cavity
eyeball: eye
lacrimal gland
extraocular muscles
temporomandibular joint: tmj
masseter
temporalis
medial pterygoid
lateral pterygoid
buccinator
orbicularis oculi
orbicularis oris
platysma
sternocleidomastoid
scalene muscles: anterior scalene | middle scalene | posterior scalene
digastric
mylohyoid
geniohyoid
stylohyoid
omohyoid
sternohyoid
sternothyroid
thyrohyoid
larynx
pharynx
thyroid gland: thyroid
parathyroid glands: parathyroid gland
parotid gland
submandibular gland
sublingual gland
tongue
tonsils: tonsil
nasal cavity
paranasal sinuses: paranasal sinus | maxillary sinus | frontal sinus
cranial nerves: cranial nerve
olfactory nerve
optic nerve
oculomotor nerve
trochlear nerve
trigeminal nerve
abducens nerve
facial nerve
vestibulocochlear nerve
glossopharyngeal nerve
accessory nerve: spinal accessory nerve
hypoglossal nerve
ansa cervicalis
cervical plexus
common carotid artery
internal carotid artery
external carotid artery
internal jugular vein
external jugular vein
vertebral artery
facial artery
maxillary artery
superficial temporal artery
carotid sheath
anterior triangle of the neck: anterior triangle
posterior triangle of the neck: posterior triangle
brain
cerebrum
cerebellum
brainstem
meninges: dura mater | arachnoid mater | pia mater
circle of willis
dural venous sinuses: dural venous sinus | sigmoid sinus | cavernous sinus | superior sagittal sinus
cerebrospinal fluid: csf
pterygopalatine fossa
infratemporal fossa
middle ear
inner ear
external ear
tympanic membrane: eardrum
cochlea
# ---- Back ----
vertebral column: spinal column
vertebrae: vertebra
cervical vertebrae: cervical vertebra
thoracic vertebrae: thoracic vertebra
lumbar vertebrae: lumbar vertebra
intervertebral disc: intervertebral disk
spinal cord
spinal nerves: spinal nerve
dorsal root ganglion
cauda equina
erector spinae: iliocostalis | longissimus | spinalis
multifidus
semispinalis
splenius capitis
splenius cervicis
suboccipital muscles
thoracolumbar fascia
ligamentum flavum
anterior longitudinal ligament
posterior longitudinal ligament
vertebral canal
epidural space
triangle of auscultation
lumbar triangle
# ---- Lymph and skin ----
lymph nodes: lymph node
dermatomes: dermatome
myotomes: myotome
"""


def _build_terms(text: str) -> dict[str, tuple[str, ...]]:
    """Turn the lines above into {label: (aliases...)}. The first line that uses an alias keeps it."""
    terms: dict[str, tuple[str, ...]] = {}
    used: set[str] = set()
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        label, _, rest = line.partition(":")
        label = label.strip().casefold()
        if not label or label in terms:
            continue
        aliases = [label] + [a.strip().casefold() for a in rest.split("|") if a.strip()]
        keep = tuple(dict.fromkeys(a for a in aliases if a not in used))
        if not keep:
            continue
        used.update(keep)
        terms[label] = keep
    return terms


ANATOMY_TERMS = _build_terms(_TERM_LINES)

_WORD = re.compile(r"[a-z0-9]+")


def _words(text: str) -> list[str]:
    return _WORD.findall(text)


# alias (as words joined by one space) -> label. Matching looks at runs of words, so it stays fast.
_ALIAS_TO_TOPIC: dict[str, str] = {}
for _label, _aliases in ANATOMY_TERMS.items():
    for _alias in _aliases:
        _ALIAS_TO_TOPIC[" ".join(_words(_alias))] = _label
_MAX_WORDS = max((len(a.split()) for a in _ALIAS_TO_TOPIC), default=1)
_ORDER = {label: i for i, label in enumerate(ANATOMY_TERMS)}


def extract_anatomy_keywords(question: str) -> list[str]:
    """Return unique recognized anatomy topics, never the original question."""
    if not isinstance(question, str):
        return []

    words = _words(question.casefold()[:2000])
    found = set()
    for i in range(len(words)):
        for n in range(1, min(_MAX_WORDS, len(words) - i) + 1):
            label = _ALIAS_TO_TOPIC.get(" ".join(words[i:i + n]))
            if label:
                found.add(label)

    return sorted(found, key=_ORDER.__getitem__)


def extract_lecture_topics(question: str, lecture_names: list[str]) -> list[str]:
    """Match question text against known lecture titles."""
    if not isinstance(question, str):
        return []

    text = question.casefold()[:2000]
    found = []

    for lecture in lecture_names:
        if not isinstance(lecture, str):
            continue

        name = lecture.strip()
        if not 3 <= len(name) <= 120:
            continue

        normalized = name.replace("_", " ").replace("-", " ")
        normalized = re.sub(r"\.(pdf|docx|pptx?)$", "", normalized, flags=re.I)
        normalized = re.sub(r"\s+", " ", normalized).strip()

        if not normalized:
            continue

        pattern = r"(?<!\w)" + re.escape(normalized.casefold()) + r"(?!\w)"

        if re.search(pattern, text):
            found.append(name)

    return list(dict.fromkeys(found))