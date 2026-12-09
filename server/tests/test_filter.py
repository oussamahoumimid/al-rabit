import pytest

from app.game.models import GameError
from app.moderation.filter import ContentFilter, arabic_ratio, check_link


@pytest.fixture(scope="module")
def cf():
    return ContentFilter.from_file()


@pytest.mark.parametrize(
    "text",
    [
        "يا قحبة",  # plain
        "يا قَحْبَة",  # with diacritics
        "يا قحــــبة",  # stretched with tatweel
        "يا قححححبة",  # repeated letters
        "ق ح ب ة",  # split letters
        "ق.ح.ب.ه",  # split with dots, ه instead of ة
        "وكس",  # attached prefix on a whole-word term
        "الله يلعن الدنيا",  # phrase
        "يا ابن الكلب",  # phrase
        "شرموطه",  # anywhere-term
    ],
)
def test_blocked(cf, text):
    assert cf.is_blocked(text)


@pytest.mark.parametrize(
    "text",
    [
        "أكلت كسرة خبز",  # contains كس inside a normal word
        "الزجاج مكسور",
        "كسل الطالب",
        "زبدة وزبيب على الخبز",  # contains زب
        "الزبون دائماً على حق",
        "الكلب صديق وفي",  # animal words are allowed
        "حمار يجر عربة",
        "عرض خاص في المخبز",  # عرض vs عرص
        "خولة تحب الرسم",  # a name containing خول
        "نيكل لامع",
        "كسكس بالخضر يوم الجمعة",  # couscous contains سكس
        "طبق الكسكسي لذيذ",
        "الحديقة جميلة في الربيع",
    ],
)
def test_innocent(cf, text):
    assert not cf.is_blocked(text)


@pytest.mark.parametrize(
    "text, code",
    [
        ("زوروا www.example.com الآن", "link_has_url"),
        ("انظر https://abc.org هنا", "link_has_url"),
        ("راسلني على x@y.com يا صديقي", "link_has_url"),
        ("اتصل على 0555 12 34 56", "link_has_number"),
        ("اتصل ٠٥٥٥١٢٣٤٥٦ الآن", "link_has_number"),
        ("both are very cute animals", "link_not_arabic"),
        ("ana w enta 3la tool", "link_not_arabic"),
        ("كلاهما قحبة", "link_blocked"),
    ],
)
def test_check_link_rejects(cf, text, code):
    with pytest.raises(GameError, match=code):
        check_link(text, cf)


@pytest.mark.parametrize(
    "text",
    [
        "كلاهما يعمل بصمت طوال اليوم",
        "النملة تقرأ في المكتبة منذ 2020",  # a short number is fine
        "كلاهما يحب الـ WiFi السريع",  # a little Latin is fine
        "واش راك؟ كلاهما يحبو الشمس",  # dialect is welcome
    ],
)
def test_check_link_accepts(cf, text):
    check_link(text, cf)


def test_arabic_ratio():
    assert arabic_ratio("نملة") == 1
    assert arabic_ratio("abc") == 0
    assert arabic_ratio("123") == 0
