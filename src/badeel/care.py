"""When a medicine with the same ingredient is still not a free choice.

Three levels. NONE: any pharmacist can offer the alternative. DOCTOR: it is shown, with the
reason to ask the doctor first. SPECIALIST: no alternative is shown at all, only who makes it.

The rules follow the UK Specialist Pharmacy Service's list of medicines to prescribe by brand
and the MHRA's categories of antiseizure medicines (see docs/safety.md), with the few narrow
margin medicines that regulators elsewhere list. When a rule is in doubt, the stricter applies.
"""

from __future__ import annotations

import re

NONE, DOCTOR, SPECIALIST = 0, 1, 2
CANCER = re.compile(
    r"NEOPLAS|CANCER|CHEMOTHER|TUMOU?R|LEUK[AE]*MI|KINASE INHIB|CYTOTOXIC", re.IGNORECASE
)
BIOLOGIC = re.compile(
    r"MAB\b|CEPT\b|INSULIN|POI?ETIN|GRASTIM|INTERFERON|HEPARIN|[A-Z]PARIN\b|IMMUNOGLOBULIN|"
    r"GONADOTROPHIN|FOLLITROPIN|LUTROPIN|SOMATROPIN|FACTOR (?:VII|VIII|IX|XIII)|VACCINE|TOXIN|"
    r"GLUTIDE|TIRZEPATIDE|EXENATIDE|ALBUMIN|KINASE\b|TEPLASE|TERIPARATIDE|DENOSUMAB|ANTITHYMO|"
    r"ANTIVENOM|ANTITOXIN|TETANUS|DIPHTHERIA|PERTUSSIS|HIRUDIN|GLUCAGON|CALCITONIN|"
    r"IMMUNE GLOBULIN|GAMMAGLOBULIN|GLUCERASE|ESTERASE INHIBITOR|PLOSTIM|PORACTANT|SIRAN\b"
)
CELL = {  # cancer and transplant medicines whose class is sometimes missing from the label
    *("METHOTREXATE", "CYCLOPHOSPHAMIDE", "MERCAPTOPURINE", "TAMOXIFEN", "LETROZOLE", "IMATINIB"),
    *("ANASTROZOLE", "BICALUTAMIDE", "CAPECITABINE", "HYDROXYUREA", "BUSULFAN", "CHLORAMBUCIL"),
    *("DOXORUBICIN", "PACLITAXEL", "DOCETAXEL", "CISPLATIN", "CARBOPLATIN", "OXALIPLATIN"),
    *("LENALIDOMIDE", "THALIDOMIDE", "MELPHALAN", "TEMOZOLOMIDE", "EXEMESTANE", "FLUTAMIDE"),
    *("AMPHOTERICIN B", "CICLOSPORIN", "TACROLIMUS", "SIROLIMUS", "EVEROLIMUS", "CLOZAPINE"),
    *("MYCOPHENOLATE MOFETIL", "MYCOPHENOLATE SODIUM", "MYCOPHENOLIC ACID", "MYCOPHENOLATE"),
    *("ABIRATERONE", "APALUTAMIDE", "DAROLUTAMIDE", "ENZALUTAMIDE", "NILUTAMIDE", "MEGESTROL"),
    *("BLEOMYCIN", "CLADRIBINE", "CYTARABINE", "DECITABINE", "AZACITIDINE", "FLUDARABINE"),
    *("GOSERELIN", "LEUPRORELIN", "LEUPROLIDE", "TRIPTORELIN", "DEGARELIX", "FULVESTRANT"),
    *("IXAZOMIB", "BORTEZOMIB", "CARFILZOMIB", "STRONTIUM-89 CHLORIDE", "PASIREOTIDE"),
    *("AMPHOTERICIN B LIPOSOMAL", "AZATHIOPRINE", "OCTREOTIDE", "LANREOTIDE", "MITOTANE"),
}
# Names that say what a medicine is, whatever class the list gives it. The four kinase inhibitors
# used for joints and skin, and the one for scarred lungs, are not cancer medicines.
TARGETED = re.compile(r"(?:TINIB|CICLIB|RAFENIB|METINIB|ZOMIB|LISIB|PARIB|DEGIB|CLAX)$")
NOT_CANCER = {"TOFACITINIB", "BARICITINIB", "UPADACITINIB", "ABROCITINIB", "NINTEDANIB"}
FOLLOWED = {  # started and followed by a specialist, often with blood tests
    *("TOFACITINIB", "BARICITINIB", "UPADACITINIB", "ABROCITINIB", "LEFLUNOMIDE"),
    *("TERIFLUNOMIDE", "FINGOLIMOD", "SIPONIMOD", "PONESIMOD", "DIMETHYL", "DIMETHYL FURMARATE"),
    *("BOSENTAN", "AMBRISENTAN", "MACITENTAN", "SELEXIPAG", "NINTEDANIB", "PIRFENIDONE"),
    *("DOLUTEGRAVIR", "RALTEGRAVIR", "EFAVIRENZ", "NEVIRAPINE", "LAMIVUDINE", "ZIDOVUDINE"),
    *("STAVUDINE", "RITONAVIR", "ENTECAVIR", "ADEFOVIR", "TELBIVUDINE", "RIBAVIRIN"),
    *("TENOFOVIR DISOPROXIL", "TENOFOVIR ALAFENAMIDE", "SOFOSBUVIR", "DACLATASVIR"),
    *("LEDIPASVIR", "VELPATASVIR", "VOXILAPREVIR", "SIMEPREVIR", "OMBITASVIR", "PARITAPREVIR"),
    *("ELBASVIR", "GRAZOPREVIR", "BOCEPREVIR", "VALGANCICLOVIR", "GANCICLOVIR", "ANAGRELIDE"),
    *("DEFERASIROX", "DEFERIPRONE", "ELTROMBOPAG OLAMINE", "RISDIPLAM", "MIGLUSTAT"),
    *("OBETICHOLIC ACID", "ACITRETIN", "ISOTRETINOIN", "CABERGOLINE", "TOLVAPTAN"),
}
SEIZURES = {  # MHRA categories 1 and 2
    *("CARBAMAZEPINE", "PHENOBARBITAL", "PHENYTOIN", "PRIMIDONE", "CLOBAZAM", "CLONAZEPAM"),
    *("ESLICARBAZEPINE", "LAMOTRIGINE", "OXCARBAZEPINE", "PERAMPANEL", "RUFINAMIDE"),
    *("TOPIRAMATE", "VALPROATE", "VALPROIC ACID", "DIVALPROEX", "ZONISAMIDE", "RETIGABINE"),
}
NARROW = {  # the dose that helps and the dose that harms are close
    *("LITHIUM", "LITHIUM CARBONATE", "THEOPHYLLINE", "AMINOPHYLLINE", "DIGOXIN", "WARFARIN"),
    *("LEVOTHYROXINE", "LIOTHYRONINE", "FLECAINIDE", "AMIODARONE", "QUINIDINE"),
    *("PHENINDIONE", "THEOPHYLLINE GLYCINATE"),
}
CONTROLLED = {
    *("MORPHINE", "OXYCODONE", "FENTANYL", "TRAMADOL", "BUPRENORPHINE", "PETHIDINE", "CODEINE"),
    *("METHYLPHENIDATE", "DIAZEPAM", "ALPRAZOLAM", "BROMAZEPAM", "LORAZEPAM", "MIDAZOLAM"),
    *("ZOLPIDEM", "ZOPICLONE", "ESZOPICLONE", "NALBUPHINE", "KETAMINE", "PREGABALIN"),
    *("OXAZEPAM", "CHLORDIAZEPOXIDE", "CLORAZEPATE", "TETRAZEPAM", "ZALEPLON", "HYDROMORPHONE"),
    *("REMIFENTANIL", "ESKETAMINE"),
}
REASONS = {  # why: (Arabic, English)
    "cancer": (
        "من أدوية الأورام أو زراعة الأعضاء: لا يُغيَّر نوعه إلا بقرار الطبيب المعالج.",
        "A cancer or transplant medicine: only the treating doctor may change the product.",
    ),
    "biologic": (
        "دواء حيوي: المنتجات المختلفة ليست نسخًا متطابقة، ولا يُبدَّل إلا بقرار الطبيب.",
        "A biological medicine: products are not exact copies, so only a doctor may switch.",
    ),
    "seizures": (
        "من أدوية الصرع: اختلاف بسيط بين الشركات قد يعيد النوبات. اسأل طبيبك قبل أي تغيير.",
        "An antiseizure medicine: a small difference between makers can bring seizures back."
        " Ask your doctor before any change.",
    ),
    "narrow": (
        "الفرق بين الجرعة النافعة والضارة صغير. اسأل طبيبك قبل أي تغيير، فقد يلزم تحليل.",
        "The dose that helps and the dose that harms are close. Ask your doctor before any"
        " change; a blood test may be needed.",
    ),
    "followed": (
        "دواء يبدؤه طبيب متخصص ويتابعه، وكثيرًا ما يحتاج تحاليل. اسأله قبل أي تغيير.",
        "Started and followed by a specialist, often with blood tests. Ask them before any change.",
    ),
    "slow": (
        "مفعوله ممتد، وطريقة خروجه من القرص تختلف من شركة لأخرى. اسأل طبيبك أو الصيدلي.",
        "It is released slowly, and each maker does that differently. Ask your doctor or"
        " pharmacist.",
    ),
    "device": (
        "جهاز الاستنشاق أو اللصقة يختلف من شركة لأخرى، وقد تختلف الجرعة التي تصل. اسأل طبيبك.",
        "Inhalers and patches differ between makers, and so can the dose that arrives. Ask your"
        " doctor.",
    ),
    "controlled": (
        "دواء خاضع للرقابة: لا يُصرف ولا يُبدَّل إلا بروشتة.",
        "A controlled medicine: it is dispensed and changed only on a prescription.",
    ),
    "clinic": (
        "يُعطى بالحقن: اختيار المنتج وطريقة إعطائه للطبيب أو المستشفى.",
        "Given by injection: the doctor or hospital chooses the product and how it is given.",
    ),
}


LOCAL = {"cream", "ointment", "gel", "skin solution", "eye drops", "eye ointment"}


def _targeted(names: set[str], family: str) -> bool:
    """Cancer medicines known by their name, their route or by standing alone."""
    if any(TARGETED.search(n) for n in names - NOT_CANCER):
        return family not in LOCAL  # a ruxolitinib cream is for vitiligo
    if names == {"TRETINOIN"}:
        return family == "capsule"  # on the skin it is for acne
    return names == {"CYPROTERONE"}  # with an oestrogen it is a contraceptive


def care(ingredients, family: str, release: str, drug_class: str = "") -> tuple[int, str]:
    """How careful to be with a group of products, and why."""
    names = set(ingredients)
    if names & CELL or CANCER.search(drug_class) or _targeted(names, family):
        return SPECIALIST, "cancer"
    if any(BIOLOGIC.search(n) for n in names):
        return SPECIALIST, "biologic"
    if any("IRON" in n or "FERR" in n for n in names) and family in ("injection", "infusion"):
        return SPECIALIST, "clinic"
    if names & SEIZURES:
        return DOCTOR, "seizures"
    if names & NARROW:
        return DOCTOR, "narrow"
    if names & CONTROLLED:
        return DOCTOR, "controlled"
    if names & FOLLOWED and family not in LOCAL:
        return DOCTOR, "followed"
    if family in ("inhaler", "patch", "pen"):
        return DOCTOR, "device"
    if release == "modified" or "MESALAZINE" in names:
        return DOCTOR, "slow"
    if family in ("injection", "infusion"):
        return DOCTOR, "clinic"
    return NONE, ""
