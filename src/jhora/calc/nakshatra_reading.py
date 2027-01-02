"""Birth → Nakshatras: the birth (Janma) nakshatra and an AI report on it
(Current Nakshatra, Your Strengths, Your Weaknesses, Your Shakti).

The Janma nakshatra is the Moon's nakshatra at birth. Its lore follows
common practice: presiding deity and symbol, the seven-fold nature
(Dhruva, Chara, Ugra, Mishra, Kshipra, Mridu, Tikshna; Muhurta
Chintamani), gana, yoni and nadi (Ashta Koota), and the Shakti of each
nakshatra from the Taittiriya Brahmana as given by David Frawley.
"""

from __future__ import annotations

from typing import Dict, NamedTuple

from jhora.charts.chart import ChartData
from jhora.types.graha import Graha
from jhora.types.nakshatra import Nakshatra as N


class NakshatraLore(NamedTuple):
    deity: str
    symbol: str
    shakti: str  # the power's name
    shakti_meaning: str


LORE: Dict[N, NakshatraLore] = {
    N.ASVINI: NakshatraLore("the Ashwini Kumaras (divine physicians)",
                            "a horse's head", "Shidhravyapani Shakti",
                            "the power to reach things quickly"),
    N.BHARANI: NakshatraLore("Yama (lord of death and dharma)",
                             "the yoni (womb)", "Apabharani Shakti",
                             "the power to take away and carry to "
                             "completion"),
    N.KRITTIKA: NakshatraLore("Agni (fire)", "a razor or flame",
                              "Dahana Shakti", "the power to burn and "
                              "purify"),
    N.ROHINI: NakshatraLore("Brahma / Prajapati (the creator)",
                            "an ox cart or chariot", "Rohana Shakti",
                            "the power of growth"),
    N.MRIGASHIRA: NakshatraLore("Soma (the Moon's nectar)",
                                "a deer's head", "Prinana Shakti",
                                "the power to give fulfilment"),
    N.ARDRA: NakshatraLore("Rudra (the storm god)", "a teardrop",
                           "Yatna Shakti", "the power of effort"),
    N.PUNARVASU: NakshatraLore("Aditi (mother of the gods)",
                               "a quiver of arrows", "Vasutva Prapana "
                               "Shakti", "the power to gain wealth and "
                               "renewal"),
    N.PUSHYA: NakshatraLore("Brihaspati (teacher of the gods)",
                            "a cow's udder", "Brahmavarchasa Shakti",
                            "the power of spiritual energy"),
    N.ASHLESHA: NakshatraLore("the Nagas (serpent deities)",
                              "a coiled serpent", "Visasleshana Shakti",
                              "the power to inflict poison (and to "
                              "paralyse a threat)"),
    N.MAGHA: NakshatraLore("the Pitris (ancestors)", "a royal throne",
                           "Tyage Kshepani Shakti",
                           "the power to leave the body (release)"),
    N.PURVA_PHALGUNI: NakshatraLore("Bhaga (god of delight and fortune)",
                                    "the front legs of a bed",
                                    "Prajanana Shakti",
                                    "the power of procreation"),
    N.UTTARA_PHALGUNI: NakshatraLore("Aryaman (god of contracts and "
                                     "union)", "the back legs of a bed",
                                     "Chayani Shakti", "the power of "
                                     "accumulation through union"),
    N.HASTA: NakshatraLore("Savitar (the creative Sun)", "a hand",
                           "Hasta Sthapaniya Agama Shakti",
                           "the power to gain what is sought and place it "
                           "in one's hands"),
    N.CHITRA: NakshatraLore("Tvashtar / Vishwakarma (the divine "
                            "craftsman)", "a bright jewel",
                            "Punya Cayani Shakti",
                            "the power to accumulate merit"),
    N.SWATI: NakshatraLore("Vayu (the wind)", "a young shoot swaying in "
                           "the wind", "Pradhvamsa Shakti",
                           "the power to scatter like the wind"),
    N.VISHAKHA: NakshatraLore("Indra and Agni", "a triumphal arch",
                              "Vyapana Shakti",
                              "the power to achieve many fruits"),
    N.ANURADHA: NakshatraLore("Mitra (god of friendship)", "a lotus",
                              "Radhana Shakti", "the power of worship"),
    N.JYESHTHA: NakshatraLore("Indra (king of the gods)",
                              "an earring or umbrella", "Arohana Shakti",
                              "the power to rise and conquer"),
    N.MULA: NakshatraLore("Nirriti (goddess of dissolution)",
                          "a bunch of roots", "Barhana Shakti",
                          "the power to uproot and destroy"),
    N.PURVA_SHADHA: NakshatraLore("Apas (the waters)", "an elephant tusk "
                                  "or fan", "Varchograhana Shakti",
                                  "the power of invigoration"),
    N.UTTARA_SHADHA: NakshatraLore("the Vishvedevas (universal gods)",
                                   "an elephant tusk",
                                   "Apradhrisya Shakti", "the power to "
                                   "grant unchallengeable victory"),
    N.SHRAVANA: NakshatraLore("Vishnu (the preserver)",
                              "an ear (or three footprints)",
                              "Samhanana Shakti",
                              "the power of connection"),
    N.DHANISHTA: NakshatraLore("the eight Vasus", "a drum",
                               "Khyapayitri Shakti",
                               "the power to give abundance and fame"),
    N.SHATABHISHA: NakshatraLore("Varuna (lord of the cosmic waters)",
                                 "an empty circle", "Bheshaja Shakti",
                                 "the power of healing"),
    N.PURVA_BHADRAPADA: NakshatraLore("Aja Ekapada (the one-footed "
                                      "goat)", "the front of a funeral "
                                      "cot", "Yajamana Udyamana Shakti",
                                      "the power to raise the spiritual "
                                      "level"),
    N.UTTARA_BHADRAPADA: NakshatraLore("Ahir Budhnya (serpent of the "
                                       "deep)", "the back of a funeral "
                                       "cot", "Varshodyamana Shakti",
                                       "the power to bring the rain"),
    N.REVATI: NakshatraLore("Pushan (the nourisher and guide)",
                            "a fish (or drum)", "Kshiradyapani Shakti",
                            "the power of nourishment"),
}

#: Seven-fold nature of the nakshatras (Muhurta Chintamani).
NATURE: Dict[N, str] = {}
for _nature, _naks in (
        ("Dhruva (fixed): stable, enduring, good for lasting work",
         (N.ROHINI, N.UTTARA_PHALGUNI, N.UTTARA_SHADHA,
          N.UTTARA_BHADRAPADA)),
        ("Chara (movable): changeable, mobile, restless",
         (N.PUNARVASU, N.SWATI, N.SHRAVANA, N.DHANISHTA, N.SHATABHISHA)),
        ("Ugra (fierce): intense, forceful, combative",
         (N.BHARANI, N.MAGHA, N.PURVA_PHALGUNI, N.PURVA_SHADHA,
          N.PURVA_BHADRAPADA)),
        ("Mishra (mixed): sharp yet gentle, both hot and cool",
         (N.KRITTIKA, N.VISHAKHA)),
        ("Kshipra (swift): quick, light, skilful, good at trade",
         (N.ASVINI, N.PUSHYA, N.HASTA)),
        ("Mridu (soft): gentle, artistic, friendly",
         (N.MRIGASHIRA, N.CHITRA, N.ANURADHA, N.REVATI)),
        ("Tikshna (sharp): penetrating, piercing, drawn to the hidden",
         (N.ARDRA, N.ASHLESHA, N.JYESHTHA, N.MULA))):
    for _n in _naks:
        NATURE[_n] = _nature


def _lord(nak: N) -> Graha:
    lord = nak.lord
    return lord if isinstance(lord, Graha) else Graha[str(lord).upper()]


def _nak_name(nak: N) -> str:
    from jhora.calc.chart_reading import _NAK_ALIASES
    name = nak.name.replace("_", " ").title()
    return _NAK_ALIASES.get(name, name)


def janma_nakshatra(cd: ChartData) -> N:
    return cd.moon.nakshatra


def report_facts(cd: ChartData) -> str:
    """The Janma nakshatra and its lore, as plain text for the AI report."""
    from jhora.calc.avakahada import avakahada
    from jhora.calc.placement_reading import _placement_bits
    from jhora.interpreter.texts import NAKSHATRA_MEANINGS
    nak = janma_nakshatra(cd)
    lore = LORE[nak]
    av = avakahada(cd.moon.longitude)
    name = _nak_name(nak)
    lord = _lord(nak)
    lines = [f"JANMA NAKSHATRA (the Moon's at birth): {name}, pada "
             f"{cd.moon.nakshatra_pada}",
             f"Natal Lagna: {cd.lagna.rasi.full_name}; natal Moon: "
             f"{cd.moon.rasi_name} {cd.moon.degrees_in_rasi:.1f}°",
             f"Deity: {lore.deity}",
             f"Symbol: {lore.symbol}",
             f"Nature: {NATURE[nak]}",
             f"Gana: {av['gana']}; yoni: {av['yoni']}; nadi: {av['nadi']}",
             f"Naming syllable for this pada: \"{av['nama_syllable']}\""]
    meaning = NAKSHATRA_MEANINGS.get(name)
    if meaning:
        lines.append(f"Meaning (engine): {meaning}")
    lines.append(f"Nakshatra lord {lord.name.title()} in the birth chart: "
                 + "; ".join(_placement_bits(cd, lord)))
    lines.append(f"Shakti: {lore.shakti} - {lore.shakti_meaning}")
    lag = cd.lagna.nakshatra
    lines.append(f"Lagna nakshatra: {_nak_name(lag)} pada "
                 f"{cd.lagna.nakshatra_pada} (lord {_lord(lag).name.title()}; "
                 f"deity {LORE[lag].deity})")
    return "\n".join(lines)


def summary(cd: ChartData) -> Dict[str, str]:
    """Key facts for the on-screen table."""
    from jhora.calc.avakahada import avakahada
    nak = janma_nakshatra(cd)
    lore = LORE[nak]
    av = avakahada(cd.moon.longitude)
    return {
        "Nakshatra": f"{_nak_name(nak)} (pada {cd.moon.nakshatra_pada})",
        "Lord": _lord(nak).name.title(),
        "Deity": lore.deity,
        "Symbol": lore.symbol,
        "Nature": NATURE[nak].split(":")[0],
        "Gana / Yoni / Nadi": f"{av['gana']} / {av['yoni']} / {av['nadi']}",
        "Shakti": f"{lore.shakti}: {lore.shakti_meaning}",
        "Naming syllable": av["nama_syllable"],
    }


def nakshatra_name(cd: ChartData) -> str:
    return _nak_name(janma_nakshatra(cd))

