"""Offline layout fixture. Verified titles from 10 February 2025, no article bodies."""
from creator import candidates
from common import TOPICS

DAY = "2025-02-10"
# Original source titles are retained for citation. Clues are test inputs.
ROWS = [
    ("sports/cricket/ranji-trophy-salman-nizar-hits-ton-kerala-1-run-lead-over-jk-9828866",
     "Ranji Trophy: Salman Nizar hits ton as last-wicket pair adds 81 to give Kerala 1-run lead over J&K",
     "KERALA", "Side that edged J&K by a run after Nizar's century"),
    ("sports/sport-others/national-games-dev-meena-19-soars-to-new-heights-rewrites-national-record-9828782",
     "National Games: Dev Meena, 19, soars to new heights, rewrites national record",
     "MEENA", "Dev who set a national record at age 19"),
    ("sports/cricket/why-hardik-pandya-is-team-indias-mvp-for-icc-champions-trophy-9828698",
     "Why Hardik Pandya is Team India’s MVP for ICC Champions Trophy",
     "PANDYA", "Hardik tipped as India's Champions Trophy MVP"),
    ("entertainment/telugu/nagarjuna-praises-naga-chaitanyas-performance-in-thandel-it-is-a-testament-to-your-relentless-passion-9828699",
     "Nagarjuna praises Naga Chaitanya’s performance in Thandel: ‘It is a testament to your relentless passion’",
     "THANDEL", "Film that earned Naga Chaitanya praise from Nagarjuna"),
    ("entertainment/bollywood/mamta-kulkarni-resigns-from-her-role-as-mahamandaleshwar-nearly-20-days-after-her-appointment-9828751",
     "Mamta Kulkarni resigns from her role as Mahamandaleshwar of Kinnar Akhara: ‘Some people have a problem with me…’",
     "MAMTA", "Kulkarni who stepped down from her Kinnar Akhara role"),
    ("world/china-tightens-rules-publishing-military-information-online-9828800",
     "China tightens rules on publishing military information online",
     "CHINA", "Country tightening rules on posting military information online"),
    ("business/finance-ministry-madhabi-puri-buch-sebi-allegations-9828697",
     "Sebi has ‘adequate internal mechanisms’ for addressing conflict of interest issues: Finance Ministry on allegations against Madhabi Puri Buch",
     "SEBI", "Regulator whose internal safeguards the Finance Ministry defended"),
    ("news-today/brazil-plans-levies-us-tech-firms-trump-steel-tariffs-9828685",
     "Brazil plans levies on US tech firms after Trump steel tariffs, report says",
     "BRAZIL", "Country reportedly planning levies on US tech firms over steel tariffs"),
    ("sports/cricket/ranji-trophy-shardul-thakur-the-hero-again-as-mumbai-take-control-9828757",
     "Ranji Trophy: Shardul Thakur the hero again as Mumbai take control",
     "THAKUR", "Shardul who put Mumbai on top in the Ranji Trophy"),
]


def fixture():
    stories, ideas = [], []
    for i, (path, title, answer, clue) in enumerate(ROWS):
        section = path.split("/")[0]
        topic = section if section in TOPICS else "current_affairs"
        stories.append(dict(title=title, url="https://indianexpress.com/article/" + path + "/",
                            published_date=DAY, text="", topic=topic))
        ideas.append(dict(article=i, answer=answer, clue=clue, proof=title))
    alternatives = [
        (0, "NIZAR", "Salman whose ton helped Kerala take a one-run lead"),
        (1, "DEV", "First name of the record-breaking Meena"),
        (2, "MVP", "Three-letter accolade for Hardik Pandya"),
        (3, "NAGA", "First part of Chaitanya's name in the Thandel headline"),
        (4, "KINNAR", "Akhara that saw Kulkarni resign"),
        (5, "RULES", "What China tightened for online military information"),
        (6, "BUCH", "Madhabi Puri in the Finance Ministry's response"),
        (7, "STEEL", "Metal at the centre of the tariffs that prompted Brazil's plans"),
        (8, "RANJI", "Trophy in which Shardul led Mumbai's charge"),
    ]
    for i, answer, clue in alternatives:
        ideas.append(dict(article=i, answer=answer, clue=clue, proof=stories[i]["title"]))
    return stories, ideas


def pool():
    stories, ideas = fixture()
    return candidates(ideas, stories, dict.fromkeys(TOPICS, 3))
