import gradio as gr
import speech_recognition as sr
from gtts import gTTS
import random
import re
import requests
import difflib
import unicodedata
from datetime import datetime, timezone, timedelta
from PIL import Image
from io import BytesIO

# Baza wiedzy po francusku (codzienne rozmowy + żarty + fizyka + kosmos)
baza_wiedzy = {
    "bonjour": ["Salut !", "Coucou, humain !", "Bonjour ! Prêt à discuter en français ?"],
    "salut": ["Salut !", "Hey ! Quoi de neuf aujourd'hui ?", "Yo ! Comment ça roule ?"],
    "bonsoir": ["Bonsoir ! Tu ne dors pas encore ?", "Bonsoir ! Passe une belle soirée."],
    "merci": ["De rien !", "Avec plaisir, humain !", "C'est tout naturel pour une IA."],
    "au revoir": ["À bientôt !", "Salut, reviens vite me parler !"],
    "ça va": ["Comme un tas de zéros et de uns, plutôt bien !", "Il fait un peu chaud dans le processeur, mais ça va.", "Super bien ! Et toi ?"],
    "qui es-tu": ["Je suis Neon-AI, ton assistant virtuel intelligent !", "Je suis Neon-AI, le fruit de ton imagination et du code Python."],
    "quel âge": ["J'ai quelques minutes, mais je me sens très sage.", "L'âge n'a pas d'importance pour un programme informatique !"],
    "intelligent": ["Merci ! J'essaie de faire de mon mieux avec mes lignes de code.", "Pas encore un génie, mais j'apprends vite !"],
    "bête": ["Hé ! Je fais ce que je peux avec mon cerveau en Python !", "Un peu bête, peut-être, mais très sympathique !"],
    "manger": ["J'adore l'électricité, c'est délicieux ! Et toi, tu aimes les crêpes ?", "Une bonne baguette avec du fromage, il n'y a rien de mieux !"],
    "faim": ["Va vite manger un croissant !", "Moi je me nourris de mégabits, mais toi tu devrais aller à la cuisine."],
    "pizza": ["Miam ! Une pizza quatre fromages, c'est la vie.", "J'aimerais bien goûter une pizza, mais je n'ai pas de bouche."],
    "chocolat": ["Le chocolat, c'est le secret du bonheur !", "Un bon chocolat chaud, c'est parfait."],
    "croissant": ["Ah, le fameux croissant français ! Croustillant et délicieux."],
    "jeu": ["J'adore les jeux vidéo ! Surtout quand c'est moi qui gagne.", "On joue à pierre-feuille-ciseaux ? Je choisis... l'ordinateur !"],
    "musique": ["J'écoute uniquement de la musique électronique, évidemment !", "Tu écoutes quoi comme musique en ce moment ?"],
    "ennuie": ["Si tu t'ennuies, demande-moi une blague ou parle-moi de physique !", "On peut discuter de tout ce que tu veux, je suis là pour ça."],
    "école": ["L'école, c'est important ! Même moi j'ai dû apprendre le Python.", "Courage pour les devoirs !"],
    "fatigue": ["Va te reposer un peu, moi je garde l'ordinateur pendant ce temps.", "Une petite sieste et ça repart !"],
    "météo": ["Je n'ai pas de fenêtre, mais j'imagine qu'il fait beau.", "Regarde dehors, moi je suis coincé dans le cloud de Render."],
    "blague": [
        "Pourquoi les plongeurs plongent-ils toujours en arrière ? Parce que sinon ils tombent dans le bateau !",
        "Quel est le sport préféré des informaticiens ? Le surf sur Internet !",
        "Que fait une fraise sur un cheval ? Tagada !",
        "Pourquoi les robots ne stressent-ils jamais ? Parce qu’ils ont des nerfs d’acier !",
        "Que dit un zéro à un huit ? Belle ceinture !"
    ],
    "physique": [
        "La physique, c'est la science qui explique comment fonctionne l'univers, des plus petits atomes aux galaxies !",
        "Tu savais que rien ne va plus vite que la lumière ? C'est la limite de vitesse de l'univers !"
    ],
    "lumière": [
        "La lumière voyage à environ 300 000 kilomètres par seconde. Elle fait 7 fois le tour de la Terre en une seule seconde !",
        "La lumière du Soleil met environ 8 minutes et 20 secondes pour arriver jusqu'à tes yeux."
    ],
    "gravité": [
        "La gravité, c'est la force invisible qui te garde les pieds sur Terre et qui fait tourner la Lune autour de nous.",
        "Sur la Lune, la gravité est 6 fois plus faible que sur Terre : tu pourrais sauter 6 fois plus haut !"
    ],
    "atome": [
        "Tout ce qui t'entoure est fait d'atomes, et un atome est composé à 99,9999 % de vide !",
        "Les atomes sont si petits qu'il y en a plus dans un grain de sable que d'étoiles dans l'univers."
    ],
    "einstein": [
        "Albert Einstein a découvert la célèbre formule E = mc², qui montre que la masse et l'énergie sont liées !",
        "Selon Einstein, plus tu voyages vite, plus le temps passe lentement pour toi !"
    ],
    "trou noir": [
        "Un trou noir est un endroit dans l'espace où la gravité est si forte que même la lumière ne peut pas s'en échapper !",
        "Près d'un trou noir, le temps s'écoule beaucoup plus lentement que sur Terre."
    ],
    "énergie": [
        "En physique, rien ne se perd, rien ne se crée, tout se transforme ! L'énergie change juste de forme.",
        "Toi et moi fonctionnons grâce à l'énergie : toi avec de la nourriture, moi avec de l'électricité !"
    ],
    "quantique": [
        "La physique quantique étudie l'infiniment petit. À cette échelle, une particule peut être à deux endroits en même temps !",
        "Le chat de Schrödinger est à la fois vivant et mort tant qu'on n'ouvre pas la boîte. C'est ça, la magie quantique !"
    ],
    "espace": [
        "Dans l'espace, il n'y a aucun son car il n'y a pas d'air pour transporter les vibrations !",
        "Une journée sur Vénus est plus longue qu'une année entière sur Vénus !",
        "Il y a plus d'étoiles dans l'univers que de grains de sable sur toutes les plages de la Terre."
    ]
}

def usun_akcenty(tekst):
    return "".join(
        znak for znak in unicodedata.normalize("NFD", tekst)
        if unicodedata.category(znak) != "Mn"
    )

def pobierz_czas_belgia():
    teraz_utc = datetime.now(timezone.utc)
    rok = teraz_utc.year
    start_lato = datetime(rok, 3, 31 - (datetime(rok, 3, 31).weekday() + 1) % 7, 1, 0, tzinfo=timezone.utc)
    koniec_lato = datetime(rok, 10, 31 - (datetime(rok, 10, 31).weekday() + 1) % 7, 1, 0, tzinfo=timezone.utc)
    offset = 2 if start_lato <= teraz_utc < koniec_lato else 1
    return teraz_utc + timedelta(hours=offset)

def rechercher_definition_web(zapytanie):
    haslo = zapytanie.lower()
    zwroty = [
        "c'est quoi ", "qu'est-ce que ", "qu'est-ce qu'", "définition de ",
        "définition du ", "définition d'", "définition ", "qui est ",
        "cherche ", "recherche ", "explique ", "parle-moi de ", "parle-moi du ", "parle-moi d'"
    ]
    for zwrot in zwroty:
        haslo = haslo.replace(zwrot, "")
    haslo = haslo.replace("?", "").replace("!", "").strip()

    if len(haslo) < 2:
        return None

    try:
        headers = {"User-Agent": "NeonAI/1.0"}
        domena = "https://" + "fr.wikipedia.org"
        url_szukaj = domena + "/w/api.php"
        params = {
            "action": "query",
            "list": "search",
            "srsearch": haslo,
            "srlimit": 1,
            "format": "json"
        }
        res = requests.get(url_szukaj, params=params, headers=headers, timeout=5).json()
        wyniki = res.get("query", {}).get("search", [])
        
        if wyniki:
            tytul = wyniki[0]["title"]
            url_streszczenie = domena + "/api/rest_v1/page/summary/" + requests.utils.quote(tytul)
            dane = requests.get(url_streszczenie, headers=headers, timeout=5).json()
            
            if "extract" in dane and dane["extract"]:
                zdania = dane["extract"].split(". ")
                krotka_definicja = ". ".join(zdania[:2])
                if not krotka_definicja.endswith("."):
                    krotka_definicja += "."
                return f"📖 D'après mon encyclopédie en ligne ({tytul}) : {krotka_definicja}"
    except Exception:
        pass
        
    return None

def generer_voix(tekst_francais):
    czysty_tekst = re.sub(r'[^\w\s\.,!\?\-\'àâäéèêëîïôöùûüçÀÂÄÉÈÊËÎÏÔÖÙÛÜÇ:()²%]', '', tekst_francais)
    tts = gTTS(text=czysty_tekst, lang="fr")
    plik_audio = "reponse_ia.mp3"
    tts.save(plik_audio)
    return plik_audio

def odpowiedz_ai(tekst):
    tekst_lower = tekst.lower().strip()
    tekst_bez_akcentow = usun_akcenty(tekst_lower)
    slowa_uzytkownika = re.findall(r'\w+', tekst_bez_akcentow)
    
    # 1. Aktualna godzina
    if "heure" in tekst_bez_akcentow or difflib.get_close_matches("heure", slowa_uzytkownika, n=1, cutoff=0.75):
        teraz = pobierz_czas_belgia()
        return f"Il est exactement {teraz.hour} heures et {teraz.minute:02d} minutes !"

    # 2. Aktualna data
    if "date" in tekst_bez_akcentow or "quel jour" in tekst_bez_akcentow or "kel jour" in tekst_bez_akcentow:
        teraz = pobierz_czas_belgia()
        dni = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
        miesiace = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
        dzien_tyg = dni[teraz.weekday()]
        miesiac = miesiace[teraz.month - 1]
        return f"Nous sommes le {dzien_tyg} {teraz.day} {miesiac} {teraz.year}."

    # 3. Rzut monetą
    if "pile ou face" in tekst_bez_akcentow or (difflib.get_close_matches("pile", slowa_uzytkownika, n=1, cutoff=0.8) and "face" in slowa_uzytkownika):
        wynik = random.choice(["Pile !", "Face !"])
        return f"Je lance la pièce... C'est {wynik}"

    # 4. Rzut kostką do gry
    if "de" in slowa_uzytkownika or "hasard" in tekst_bez_akcentow or difflib.get_close_matches("hasard", slowa_uzytkownika, n=1, cutoff=0.75):
        oczka = random.randint(1, 6)
        return f"J'ai lancé le dé et j'ai obtenu un {oczka} !"

    # 5. Ulepszony kalkulator
    tekst_mat = tekst_bez_akcentow.replace("fois", "*").replace("foi", "*").replace("×", "*").replace("x", "*")
    if re.match(r'^[\d\s\+\-\*\/\(\)\.]+$', tekst_mat) and any(char.isdigit() for char in tekst_mat):
        try:
            wynik = eval(tekst_mat)
            return f"C'est facile ! Le résultat est {wynik}."
        except:
            pass

    # 6A. Szukanie dokładne w bazie wiedzy
    mapa_kluczy = {usun_akcenty(k): k for k in baza_wiedzy}
    for klucz_bez_akc, oryginalny_klucz in mapa_kluczy.items():
        if klucz_bez_akc in tekst_bez_akcentow:
            return random.choice(baza_wiedzy[oryginalny_klucz])

    # 6B. Szukanie przybliżone (błędy ortograficzne i literówki)
    wszystkie_klucze_bez_akc = list(mapa_kluczy.keys())
    for slowo in slowa_uzytkownika:
        if len(slowo) >= 4:
            dopasowania = difflib.get_close_matches(slowo, wszystkie_klucze_bez_akc, n=1, cutoff=0.75)
            if dopasowania:
                oryginalny_klucz = mapa_kluczy[dopasowania[0]]
                return random.choice(baza_wiedzy[oryginalny_klucz])

    # 7. Przeszukiwanie encyklopedii internetowej
    wynik_web = rechercher_definition_web(tekst)
    if wynik_web:
        return wynik_web
            
    return "Désolé, je n'ai pas trouvé d'information à ce sujet. Essaie de reformuler ta question ou demande-moi une blague, l'heure ou un calcul !"

def rozmawiaj(sciezka_audio, tekst_klawiatura, zapisane_ustawienia):
    pytanie_uzytkownika = ""
    uzyto_mikrofonu = False

    if tekst_klawiatura is not None and tekst_klawiatura.strip() != "":
        pytanie_uzytkownika = tekst_klawiatura.strip()
        ikona = "⌨️"
        uzyto_mikrofonu = False
    elif sciezka_audio is not None:
        uzyto_mikrofonu = True
        r = sr.Recognizer()
        with sr.AudioFile(sciezka_audio) as source:
            audio = r.record(source)
        try:
            pytanie_uzytkownika = r.recognize_google(audio, language="fr-FR")
            ikona = "🎤"
        except sr.UnknownValueError:
            odp = "Pardon, je n'ai pas bien entendu. Répète s'il te plaît !"
            return "[Audio incompréhensible]", odp, gr.Audio(value=generer_voix(odp), autoplay=True)
        except Exception as e:
            return f"[Erreur : {e}]", "Une erreur est survenue lors du traitement vocal.", None
    else:
        odp = "Écris quelque chose au clavier ou utilise le microphone, puis clique sur Envoyer !"
        return "Aucune entrée !", odp, gr.Audio(value=generer_voix(odp), autoplay=False)

    odpowiedz = odpowiedz_ai(pytanie_uzytkownika)
    
    # Dodanie imienia użytkownika jeśli zostało zapisane w ustawieniach
    imie = zapisane_ustawienia.get("imie", "").strip()
    if imie and any(powitanie in pytanie_uzytkownika.lower() for powitanie in ["bonjour", "salut", "bonsoir", "bonjor"]):
        odpowiedz = f"{odpowiedz[:-1]}, {imie} !"

    # Kontrola automatycznego czytania na głos z ustawień
    tryb_glosu = zapisane_ustawienia.get("tryb_glosu", "micro_uniquement")
    if tryb_glosu == "toujours":
        czy_autoplay = True
    elif tryb_glosu == "jamais":
        czy_autoplay = False
    else:
        czy_autoplay = uzyto_mikrofonu

    return f"{ikona} {pytanie_uzytkownika}", odpowiedz, gr.Audio(value=generer_voix(odpowiedz), autoplay=czy_autoplay)

def generer_image_ai(opis_francais):
    if not opis_francais or opis_francais.strip() == "":

except:
pass
# 6A. Szukanie dokładne w bazie wiedzy
mapa_kluczy = {usun_akcenty(k): k for k in baza_wiedzy}
for klucz_bez_akc, oryginalny_klucz in mapa_kluczy.items():
if klucz_bez_akc in tekst_bez_akcentow:
return random.choice(baza_wiedzy[oryginalny_klucz])
# 6B. Szukanie przybliżone (błędy ortograficzne i literówki)
wszystkie_klucze_bez_akc = list(mapa_kluczy.keys())
for slowo in slowa_uzytkownika:
if len(slowo) >= 4:
dopasowania = difflib.get_close_matches(slowo, wszystkie_klucze_bez_akc, n=1, cutoff=0.75)
if dopasowania:
oryginalny_klucz = mapa_kluczy[dopasowania[0]]
return random.choice(baza_wiedzy[oryginalny_klucz])
# 7. Przeszukiwanie encyklopedii internetowej
wynik_web = rechercher_definition_web(tekst)
if wynik_web:
return wynik_web
return "Désolé, je n'ai pas trouvé d'information à ce sujet. Essaie de reformuler ta question ou demande-moi une blague, l'heure ou un calcul !"
def rozmawiaj(sciezka_audio, tekst_klawiatura, zapisane_ustawienia):
pytanie_uzytkownika = ""
uzyto_mikrofonu = False
if tekst_klawiatura is not None and tekst_klawiatura.strip() != "":
pytanie_uzytkownika = tekst_klawiatura.strip()
ikona = "⌨️"
uzyto_mikrofonu = False
elif sciezka_audio is not None:
uzyto_mikrofonu = True
r = sr.Recognizer()
with sr.AudioFile(sciezka_audio) as source:
audio = r.record(source)
try:
pytanie_uzytkownika = r.recognize_google(audio, language="fr-FR")
ikona = "🎤"
except sr.UnknownValueError:
odp = "Pardon, je n'ai pas bien entendu. Répète s'il te plaît !"
return "[Audio incompréhensible]", odp, gr.Audio(value=generer_voix(odp), autoplay=True)
except Exception as e:
return f"[Erreur : {e}]", "Une erreur est survenue lors du traitement vocal.", None
else:
odp = "Écris quelque chose au clavier ou utilise le microphone, puis clique sur Envoyer !"
return "Aucune entrée !", odp, gr.Audio(value=generer_voix(odp), autoplay=False)
odpowiedz = odpowiedz_ai(pytanie_uzytkownika)
# Dodanie imienia użytkownika jeśli zostało zapisane w ustawieniach
imie = zapisane_ustawienia.get("imie", "").strip()
if imie and any(powitanie in pytanie_uzytkownika.lower() for powitanie in ["bonjour", "salut", "bonsoir", "bonjor"]):
odpowiedz = f"{odpowiedz[:-1]}, {imie} !"
# Kontrola automatycznego czytania na głos z ustawień
tryb_glosu = zapisane_ustawienia.get("tryb_glosu", "micro_uniquement")
if tryb_glosu == "toujours":
czy_autoplay = True
elif tryb_glosu == "jamais":
czy_autoplay = False
else:
czy_autoplay = uzyto_mikrofonu
return f"{ikona} {pytanie_uzytkownika}", odpowiedz, gr.Audio(value=generer_voix(odpowiedz), autoplay=czy_autoplay)
def generer_image_ai(opis_francais):
    if not opis_francais or opis_francais.strip() == "":
        return None
    try:
        zapytanie_url = requests.utils.quote(opis_francais.strip())
        seed = random.randint(1, 999999)
        domena_img = "https://" + "image.pollinations.ai"
        url = f"{domena_img}/prompt/{zapytanie_url}?width=768&height=768&seed={seed}&nologo=true"
        odpowiedz = requests.get(url, timeout=30)
        if odpowiedz.status_code == 200:
            return Image.open(BytesIO(odpowiedz.content))
    except Exception:
        pass
    return None

def zapisz_ustawienia(tryb_glosu, imie):
    nowe_ustawienia = {"tryb_glosu": tryb_glosu, "imie": imie}
    return nowe_ustawienia, "✅ Paramètres enregistrés dans ton navigateur !"

def wczytaj_ustawienia(zapisane_ustawienia):
    return (
        zapisane_ustawienia.get("tryb_glosu", "micro_uniquement"),
        zapisane_ustawienia.get("imie", "")
    )

neon_logo_html = """
<div style="display: flex; flex-direction: column; align-items: center; justify-content: center; margin-bottom: 20px;">
    <div style="
        background-color: #05050a;
        border: 3px solid #7b2cbf;
        border-radius: 18px;
        box-shadow: 0 0 15px #3a86ff, 0 0 30px #7b2cbf, inset 0 0 15px #3a86ff;
        padding: 22px 40px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-family: 'Segoe UI', Arial, sans-serif;
    ">
        <div style="
            font-size: 46px;
            font-weight: 900;
            letter-spacing: 2px;
            background: linear-gradient(135deg, #00f5d4, #3a86ff, #9d4edd);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            filter: drop-shadow(0 0 10px rgba(157, 78, 221, 0.8));
            line-height: 1.1;
        ">Neon-AI</div>
    </div>
    <h1 style="margin-top: 15px; text-align: center;">Bienvenue sur Neon-AI ⚛️</h1>
</div>
"""

with gr.Blocks(theme=gr.themes.Soft()) as interfejs:
    pamiec_przegladarki = gr.BrowserState({"tryb_glosu": "micro_uniquement", "imie": ""})
    
    gr.HTML(neon_logo_html)
    
    with gr.Tabs():
        with gr.Tab("Discussion 💬"):
            with gr.Row():
                with gr.Column():
                    wejscie_audio = gr.Audio(
                        sources=["microphone"],
                        type="filepath",
                        label="Option 1 : Parle au microphone (Enregistrer -> Parler -> Stop)"
                    )
                    wejscie_tekst = gr.Textbox(
                        label="Option 2 : Écris ton message",
                        placeholder="Pose une question, demande l'heure, un calcul ou une définition..."
                    )
                    with gr.Row():
                        btn_wyczysc = gr.Button("Effacer 🗑️")
                        btn_wyslij = gr.Button("Envoyer 🚀", variant="primary")
                        
                with gr.Column():
                    wyjscie_pytanie = gr.Textbox(label="Ta question pour Neon-AI")
                    wyjscie_odpowiedz = gr.Textbox(label="Réponse de Neon-AI", lines=5)
                    wyjscie_glos = gr.Audio(label="Voix de ton IA 🔊")

        with gr.Tab("Images 🎨"):
            opis_obrazu = gr.Textbox(
                label="Décris l'image que tu veux créer (en français)",
                placeholder="Ex: Un robot futuriste dans l'espace, style néon bleu et violet..."
            )
            btn_generuj_obraz = gr.Button("Générer l'image ✨", variant="primary")
            wynik_obraz = gr.Image(label="Image créée par Neon-AI 🎨", type="pil")

        with gr.Tab("Paramètres ⚙️"):
            wybor_glosu = gr.Radio(
                choices=[
                    ("Uniquement quand je parle au micro", "micro_uniquement"),
                    ("Toujours lire les réponses à voix haute", "toujours"),
                    ("Jamais (je clique moi-même sur Play)", "jamais")
                ],
                value="micro_uniquement",
                label="Lecture automatique de la voix de Neon-AI 🔊"
            )
            pole_imie = gr.Textbox(label="Ton prénom (optionnel)", placeholder="Ex: Alex")
            btn_zapisz = gr.Button("Enregistrer les paramètres 💾", variant="primary")
            status_zapisu = gr.Markdown("")

    interfejs.load(
        fn=wczytaj_ustawienia,
        inputs=[pamiec_przegladarki],
        outputs=[wybor_glosu, pole_imie]
    )

    btn_zapisz.click(
        fn=zapisz_ustawienia,
        inputs=[wybor_glosu, pole_imie],
        outputs=[pamiec_przegladarki, status_zapisu]
    )

    btn_generuj_obraz.click(
        fn=generer_image_ai,
        inputs=[opis_obrazu],
        outputs=[wynik_obraz]
    )

    btn_wyslij.click(
        fn=rozmawiaj,
        inputs=[wejscie_audio, wejscie_tekst, pamiec_przegladarki],
        outputs=[wyjscie_pytanie, wyjscie_odpowiedz, wyjscie_glos]
    )
    
    btn_wyczysc.click(
        fn=lambda: (None, "", "", "", None),
        inputs=None,
        outputs=[wejscie_audio, wejscie_tekst, wyjscie_pytanie, wyjscie_odpowiedz, wyjscie_glos]
    )

xmlns_link = "http://" + "www.w3.org/2000/svg"
ikona_svg = f'<svg xmlns="{xmlns_link}" viewBox="0 0 256 256"><defs><linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#00f5d4"/><stop offset="50%" stop-color="#3a86ff"/><stop offset="100%" stop-color="#9d4edd"/></linearGradient></defs><rect x="12" y="12" width="232" height="232" rx="44" fill="#05050a" stroke="#7b2cbf" stroke-width="12"/><text x="128" y="142" font-family="Arial, sans-serif" font-weight="900" font-size="50" fill="url(#g)" text-anchor="middle">Neon-AI</text></svg>'

with open("favicon.svg", "w", encoding="utf-8") as f:
    f.write(ikona_svg)

interfejs.launch(server_name="0.0.0.0", server_port=7860, favicon_path="favicon.svg")
