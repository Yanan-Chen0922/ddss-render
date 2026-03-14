import re
from typing import Optional

from django.core.management.base import BaseCommand
from django.db import transaction
from argostranslate import translate

from core.models import Restaurant, RestaurantI18n


# ----------------------------
# Translation cleaning
# ----------------------------

BAD_ZH_MARKERS = [
    "语Name", "原始内容存档", "请检查url", "中文(简体", "中文(中国大陆",
    "有限公司.", "有限责任公司.", "图像", "国家情报", "反恐中心", "证监会",
]

BAD_ZH_EXACT = {
    "窗口", "革命", "制作", "用户", "结束", "连接", "键盘", "开销者",
    "英镑", "总理", "标准", "证书", "禁止", "游戏", "垃圾箱", "弯曲", "汤", "条块"
}

BRAND_ZH = {
    "subway": "赛百味",
    "burger king": "汉堡王",
    "mcdonald's": "麦当劳",
    "mcdonalds": "麦当劳",
    "kfc": "肯德基",
    "kentucky fried chicken": "肯德基",
    "starbucks": "星巴克",
    "domino's": "达美乐",
    "dominos": "达美乐",
    "pizza hut": "必胜客",
}

_re_multi_space = re.compile(r"\s+")
_re_has_hanzi = re.compile(r"[\u4e00-\u9fff]")


def clean_zh_name(en_name: str, zh_name: str) -> str:
    en = (en_name or "").strip()
    zh = (zh_name or "").strip()

    if not en:
        return zh

    low_en = en.lower().strip()
    if low_en in BRAND_ZH:
        return BRAND_ZH[low_en]

    if not zh:
        return en

    if any(m in zh for m in BAD_ZH_MARKERS):
        return en

    zh = _re_multi_space.sub(" ", zh).strip()

    if zh in BAD_ZH_EXACT:
        return en

    if not _re_has_hanzi.search(zh):
        return en

    return zh


# ----------------------------
# Basic heuristics
# ----------------------------

_ADDR_WORDS = [
    " road", " street", " st ", " avenue", " ave", " lane", " ln",
    " drive", " dr", " place", " pl", " crescent", " cres",
    " way", " park", " court", " ct", " terrace", " close",
    " boulevard", " blvd", " high street", " quay", " square", " sq ",
    " rd ", " walk", " parade", " gardens", " grove", " view",
]


def looks_like_address(s: str) -> bool:
    s2 = (s or "").strip()
    if not s2:
        return False

    if re.match(r"^\d{1,5}\s+\S+", s2):
        return True

    if re.search(r"\b[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\b", s2, flags=re.I):
        return True

    low = f" {s2.lower()} "
    return any(w in low for w in _ADDR_WORDS)


def looks_like_unit_or_floor(s: str) -> bool:
    s2 = (s or "").strip()
    if not s2:
        return False

    patterns = [
        r"^\s*unit\s*[\w\-]+(\s*[,/]\s*[\w\-]+)*\s*$",
        r"^\s*(shop|stall|kiosk)\s*#?\s*[\w\-]+\s*$",
        r"^\s*(lower|upper)\s+ground\s+floor\s*$",
        r"^\s*ground\s+floor\s*$",
        r"^\s*floor\s*\d+\s*$",
        r"^\s*basement\s*$",
        r"^\s*suite\s*[\w\-]+\s*$",
        r"^\s*room\s*[\w\-]+\s*$",
        r"^\s*block\s*[\w\-]+\s*$",
        r"^\s*\d+\s*[a-zA-Z]?\s*$",
    ]
    return any(re.match(p, s2, flags=re.I) for p in patterns)


def looks_like_code_or_gibberish(name: str) -> bool:
    s = (name or "").strip()
    if not s:
        return True
    if len(s) <= 2:
        return True
    if re.fullmatch(r"[\W_]+", s):
        return True
    if re.fullmatch(r"\d+\s*/\s*\d+", s):
        return True
    if re.search(r"\b[A-Z]{1,3}\d{1,3}\s*[A-Z]{2,3}\b", s):
        return True
    if s.count("(") >= 2 or s.count(")") >= 2:
        return True
    if s.count("(") != s.count(")"):
        return True
    return False


def looks_like_person_name(name: str) -> bool:
    s = (name or "").strip()
    if not s:
        return False
    if any(ch.isdigit() for ch in s):
        return False

    words = [w for w in re.split(r"\s+", s) if w]
    if len(words) < 2 or len(words) > 3:
        return False

    if any(tok in s for tok in ["/", "&", "@", "-", "(", ")"]):
        return False

    for w in words:
        if not re.match(r"^[A-Z][a-z]+(?:'[A-Za-z]+)?$", w):
            return False

    return True


# ----------------------------
# Food hints + brands
# ----------------------------

FOOD_HINTS = [
    " cafe", " coffee", " espresso", " matcha", " tea", " teahouse", " tea room",
    " bakery", " bake", " patisserie", " pastry", " cake", " cupcakes",
    " dessert", " desserts", " gelato", " ice cream", " chocolate", " doughnut", " donut",
    " restaurant", " ristorante", " trattoria", " kitchen",
    " eat", " eatery", " food",
    " grill", " steak", " bbq", " barbeque",
    " fried chicken", " wings", " halal",
    " burger", " burgers",
    " pizza", " pizzeria",
    " sushi", " sushi bar", " poke",
    " noodle", " noodles", " ramen", " dumpling",
    " pho", " hotpot", " malatang",
    " kebab", " kebab house",
    " doner", " döner",
    " shawarma",
    " falafel",
    " gyros",
    " curry", " tandoori", " masala", " balti",
    " wok",
    " burrito", " taco", " tortilla", " wrap",
    " sandwich", " baguette", " bagel",
    " chippy", " fish and chips", " chip shop",
    " takeaway", " take away", " take-away",
    " carry out", " carry-out", " carryout",
    " snack", " street food",
    " diner", " brunch", " deli", " bistro", " brasserie",
    " roasters", " roastery",
]

BRAND_MAP = {
    "kfc": "肯德基",
    "kentucky fried chicken": "肯德基炸鸡",
    "mcdonald's": "麦当劳",
    "mcdonalds": "麦当劳",
    "burger king": "汉堡王",
    "pizza hut": "必胜客",
    "taco bell": "塔可钟",
    "papa john's": "棒约翰披萨",
    "papa johns": "棒约翰披萨",
    "tim hortons": "天好咖啡",
    "domino's": "达美乐",
    "dominos": "达美乐",
    "starbucks": "星巴克",
    "subway": "赛百味",
    "five guys": "Five Guys",
    "greggs": "Greggs",
    "hard rock cafe": "Hard Rock Cafe",
}


def contains_food_hint(name: str) -> bool:
    s = f" {name.lower()} "
    return any(k in s for k in FOOD_HINTS)


def brand_translate(en_name: str) -> Optional[str]:
    lower_name = (en_name or "").lower()
    for k, v in BRAND_MAP.items():
        if k in lower_name:
            return v
    return None


# ----------------------------
# Aggressive non-food filters
# ----------------------------

CATERING_INTERNAL = [
    " canteen", " staff canteen", " works canteen",
    " catering", " contract catering", " hospitality",
    " within ", " in-house", " in house", " onsite", " on site",
    " head office", " hq ", " campus", " premises",
    " cafeteria", " refectory",
    " retail kiosks", " kiosk", " kiosks",
    " (not reg", " not reg",
    " network rail canteen", " rail canteen",
]

CATERING_PROVIDERS = [
    "eurest", "elior", "levy restaurants", "levy",
    "baxterstorey", "gather and gather", "gather & gather",
    "sodexo", "aramark", "compass group", "iss facility",
    "mitie", "entier", "excellent", "fusion", "abm catering",
]

EDU_CHILDCARE = [
    " nursery", " nurseries", " kindergarten", " primary", " secondary", " academy",
    " college", " university", " campus",
    " childcare", " child care", " childminding", " childminder", " creche",
    " after school", " afterschool", " out of school", " pre-5", " pre 5",
    " training", " learning", " pupil", " students union", " student union",
]

ORG_COMMUNITY = [
    " church", " parish", " chapel", " cathedral", " mosque", " temple", " gurdwara",
    " quakers", " meeting house",
    " charity", " foundation", " trust", " association", " society", " project",
    " mission", " resource centre", " resource center", " community centre", " community center",
    " union", " scio", " cic ",
]

MED_JUSTICE_GOV = [
    " hospital", " infirmary", " clinic", " medical", " dental", " dentist", " pharmacy", " gp ",
    " prison", " hm prison", " court", " police", " nhs ",
    " council", " city council", " dwp", " jobcentre", " job centre",
]

VENUES_ENT = [
    " cinema", " theatre", " museum", " gallery", " arena", " stadium", " velodrome",
    " casino", " auction", " adventure", " darts", " bowling club", " sports centre", " sports center",
    " golf club", " football club", " social club", " club ",
]

RETAIL = [
    " tesco", " asda", " morrisons", " sainsbury", " aldi", " lidl", " co-op", " coop",
    " convenience", " shop", " store", " stores", " mart", " market", " mini market", " mini-market",
    " grocer", " grocers", " supermarket", " superstore",
    " cash and carry", " cash & carry", " wholesale", " distributor", " distributors",
    " off sales", " offs", " off-licence", " off licence", " liquor", " supersaver", " bargain shop",
    " newsagent", " newsagents", " news ", " newspaper",
    " book club",
]

FUEL_STATIONS = [
    " service station", " sevice station",
    " filling station",
    " petrol", " fuel", " forecourt", " garage", " pfs ",
    " bp ", " esso", " shell",
]

LODGING = [
    " hotel", " guest house", " guesthouse", " hostel", " inn ", " lodge",
]


def should_skip_as_non_restaurant(name: str) -> bool:
    s = (name or "").strip()
    if not s:
        return True

    if looks_like_code_or_gibberish(s):
        return True
    if looks_like_unit_or_floor(s):
        return True

    if contains_food_hint(s):
        return False

    low = f" {s.lower()} "

    HARD_BLOCK = (
        " school ", " nursery ", " college ", " university ", " academy ", " campus ",
        " early years ", " oosc ", " out of school ",
        " hospital ", " nhs ", " clinic ", " health ", " wellbeing ",
        " care home ", " nursing home ", " hospice ", " prison ", " hm prison ", " hmrc ",
        " police ", " court ", " council ", " gov ", " government ",
        " church ", " chapel ", " parish ", " mosque ", " gurdwara ",
        " community ", " centre ", " center ", " charity ", " foundation ", " trust ",
        " foodbank ", " pantry ", " support service ", " recovery service ",
        " post office ", " newsagent ", " newsagents ", " pharmacy ", " chemist ",
        " hair ", " salon ", " barbers ", " beauty ",
        " hotel ", " hostel ", " travelodge ", " premier inn ", " ibis ", " hilton ", " novotel ",
        " staff restaurant ", " staff canteen ", " canteen ", " dining room ",
        " production kitchen ", " build-up unit ", " build up unit ", " unit ",
        " terminal ", " arrivals ", " departures ",
    )
    if any(k in low for k in HARD_BLOCK):
        return True

    groups = (
        CATERING_INTERNAL,
        CATERING_PROVIDERS,
        EDU_CHILDCARE,
        ORG_COMMUNITY,
        MED_JUSTICE_GOV,
        VENUES_ENT,
        RETAIL,
        FUEL_STATIONS,
        LODGING,
    )
    if any(k in low for g in groups for k in g):
        return True

    if looks_like_person_name(s):
        return True

    return False


# ----------------------------
# Command
# ----------------------------

class Command(BaseCommand):
    help = (
        "Mark restaurant/non-restaurant and translate English names to Chinese using Argos Translate. "
        "Also cleans obvious garbage translations."
    )

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=1000)
        parser.add_argument("--force", action="store_true")
        parser.add_argument("--include-address", action="store_true")
        parser.add_argument("--mark-only", action="store_true")  # 只打标不翻译
        parser.add_argument("--delete-zh-on-skip", action="store_true")  # 非餐厅时删掉已存在中文（谨慎用）

    @transaction.atomic
    def handle(self, *args, **options):
        limit = options["limit"]
        force = options["force"]
        include_address = options["include_address"]
        mark_only = options["mark_only"]
        delete_zh_on_skip = options["delete_zh_on_skip"]

        placeholder_markers = ["暂无", "待翻译", "not available"]

        translated = 0
        marked_food = 0
        marked_nonfood = 0

        restaurants = Restaurant.objects.all().order_by("id")

        for r in restaurants:
            en_obj = r.i18n.filter(lang="en").first()
            if not en_obj or not en_obj.name:
                continue

            en_name = en_obj.name.strip()

            # 地址默认跳过（除非 --include-address）
            if (not include_address) and looks_like_address(en_name):
                # 地址我们倾向于标记为非餐厅（你也可以改成不改标记）
                if r.is_food_place:
                    r.is_food_place = False
                    r.save(update_fields=["is_food_place"])
                    marked_nonfood += 1
                continue

            # 先判定是否餐饮
            is_non_food = should_skip_as_non_restaurant(en_name)

            if is_non_food:
                if r.is_food_place:
                    r.is_food_place = False
                    r.save(update_fields=["is_food_place"])
                    marked_nonfood += 1

                if delete_zh_on_skip:
                    RestaurantI18n.objects.filter(restaurant=r, lang="zh").delete()

                continue
            else:
                if not r.is_food_place:
                    r.is_food_place = True
                    r.save(update_fields=["is_food_place"])
                    marked_food += 1

            # 只打标不翻译
            if mark_only:
                continue

            zh_obj = r.i18n.filter(lang="zh").first()

            # 有正常中文且不强制就跳过
            if zh_obj and not force:
                zh = (zh_obj.name or "").strip()
                if zh and (zh != en_name) and (not any(m in zh for m in placeholder_markers)):
                    continue

            # Brand-first
            zh_name = brand_translate(en_name)

            try:
                if not zh_name:
                    zh_name = translate.translate(en_name, "en", "zh").strip()
                if not zh_name:
                    raise ValueError("Empty translation result")
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"Failed id={r.id}: {en_name} -> {e}"))
                continue

            zh_name = clean_zh_name(en_name, zh_name)

            RestaurantI18n.objects.update_or_create(
                restaurant=r,
                lang="zh",
                defaults={"name": zh_name},
            )

            translated += 1
            self.stdout.write(f"{r.id}: {en_name} -> {zh_name}")

            if translated >= limit:
                break

        self.stdout.write(self.style.SUCCESS(
            f"Done. translated={translated}, marked_food={marked_food}, marked_nonfood={marked_nonfood}"
        ))