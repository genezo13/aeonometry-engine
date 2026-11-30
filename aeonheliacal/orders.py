"""The five Orders: every IAU constellation grouped by how it entered the sky.

Gates        the 13 constellations the ecliptic crosses in the classical
             zodiac sense: the 12 signs' constellations plus Ophiuchus.
Myths        the rest of Ptolemy's 48 (Almagest, c. 150 CE), with Argo Navis
             split into Carina, Puppis and Vela, plus Coma Berenices
             (Hellenistic, separated by Mercator and Brahe).
Voyagers     the southern birds, beasts and markers of the Dutch navigators
             (Keyser & de Houtman, published by Plancius and Bayer), and
             Plancius's Columba, Crux, Monoceros and Camelopardalis.
Watchers     Hevelius's seven (Firmamentum Sobiescianum, 1690).
Instruments  Lacaille's fourteen (1756), named for tools of science and art.
"""

ORDERS = ("Gates", "Myths", "Voyagers", "Watchers", "Instruments")

CONSTELLATIONS = {
    # Gates
    "Ari": ("Aries", "Gates"), "Tau": ("Taurus", "Gates"), "Gem": ("Gemini", "Gates"),
    "Cnc": ("Cancer", "Gates"), "Leo": ("Leo", "Gates"), "Vir": ("Virgo", "Gates"),
    "Lib": ("Libra", "Gates"), "Sco": ("Scorpius", "Gates"), "Oph": ("Ophiuchus", "Gates"),
    "Sgr": ("Sagittarius", "Gates"), "Cap": ("Capricornus", "Gates"), "Aqr": ("Aquarius", "Gates"),
    "Psc": ("Pisces", "Gates"),
    # Myths
    "And": ("Andromeda", "Myths"), "Aql": ("Aquila", "Myths"), "Ara": ("Ara", "Myths"),
    "Aur": ("Auriga", "Myths"), "Boo": ("Bootes", "Myths"), "CMa": ("Canis Major", "Myths"),
    "CMi": ("Canis Minor", "Myths"), "Cas": ("Cassiopeia", "Myths"), "Cen": ("Centaurus", "Myths"),
    "Cep": ("Cepheus", "Myths"), "Cet": ("Cetus", "Myths"), "CrA": ("Corona Australis", "Myths"),
    "CrB": ("Corona Borealis", "Myths"), "Crv": ("Corvus", "Myths"), "Crt": ("Crater", "Myths"),
    "Cyg": ("Cygnus", "Myths"), "Del": ("Delphinus", "Myths"), "Dra": ("Draco", "Myths"),
    "Equ": ("Equuleus", "Myths"), "Eri": ("Eridanus", "Myths"), "Her": ("Hercules", "Myths"),
    "Hya": ("Hydra", "Myths"), "Lep": ("Lepus", "Myths"), "Lup": ("Lupus", "Myths"),
    "Lyr": ("Lyra", "Myths"), "Ori": ("Orion", "Myths"), "Peg": ("Pegasus", "Myths"),
    "Per": ("Perseus", "Myths"), "PsA": ("Piscis Austrinus", "Myths"), "Sge": ("Sagitta", "Myths"),
    "Ser": ("Serpens", "Myths"), "Tri": ("Triangulum", "Myths"), "UMa": ("Ursa Major", "Myths"),
    "UMi": ("Ursa Minor", "Myths"), "Car": ("Carina", "Myths"), "Pup": ("Puppis", "Myths"),
    "Vel": ("Vela", "Myths"), "Com": ("Coma Berenices", "Myths"),
    # Voyagers
    "Aps": ("Apus", "Voyagers"), "Cha": ("Chamaeleon", "Voyagers"), "Dor": ("Dorado", "Voyagers"),
    "Gru": ("Grus", "Voyagers"), "Hyi": ("Hydrus", "Voyagers"), "Ind": ("Indus", "Voyagers"),
    "Mus": ("Musca", "Voyagers"), "Pav": ("Pavo", "Voyagers"), "Phe": ("Phoenix", "Voyagers"),
    "TrA": ("Triangulum Australe", "Voyagers"), "Tuc": ("Tucana", "Voyagers"), "Vol": ("Volans", "Voyagers"),
    "Col": ("Columba", "Voyagers"), "Cru": ("Crux", "Voyagers"), "Mon": ("Monoceros", "Voyagers"),
    "Cam": ("Camelopardalis", "Voyagers"),
    # Watchers
    "CVn": ("Canes Venatici", "Watchers"), "Lac": ("Lacerta", "Watchers"), "LMi": ("Leo Minor", "Watchers"),
    "Lyn": ("Lynx", "Watchers"), "Sct": ("Scutum", "Watchers"), "Sex": ("Sextans", "Watchers"),
    "Vul": ("Vulpecula", "Watchers"),
    # Instruments
    "Ant": ("Antlia", "Instruments"), "Cae": ("Caelum", "Instruments"), "Cir": ("Circinus", "Instruments"),
    "For": ("Fornax", "Instruments"), "Hor": ("Horologium", "Instruments"), "Men": ("Mensa", "Instruments"),
    "Mic": ("Microscopium", "Instruments"), "Nor": ("Norma", "Instruments"), "Oct": ("Octans", "Instruments"),
    "Pic": ("Pictor", "Instruments"), "Ret": ("Reticulum", "Instruments"), "Scl": ("Sculptor", "Instruments"),
    "Tel": ("Telescopium", "Instruments"), "Pyx": ("Pyxis", "Instruments"),
}


def order_of(abbr):
    return CONSTELLATIONS[abbr][1]


def name_of(abbr):
    return CONSTELLATIONS[abbr][0]
