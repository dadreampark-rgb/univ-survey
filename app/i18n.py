"""학생 응답 화면의 다국어 문구.

※ 한국어·영어 외 번역(중국어·베트남어·우즈베크어·몽골어·일본어·아랍어)은 초안이다. 협의회 실무자 TF와 유학생 도우미의 검수를 거쳐 확정한다.
"""

LANGUAGES = {
    "ko": "한국어",
    "en": "English",
    "zh": "中文",
    "vi": "Tiếng Việt",
    "uz": "Oʻzbekcha",
    "mn": "Монгол",
    "ja": "日本語",
    "ar": "العربية",
}

# 오른쪽에서 왼쪽으로 쓰는 언어 (응답 화면을 dir="rtl"로 표시)
RTL = {"ar"}

UI = {
    "ko": {
        "choose_lang": "언어를 선택하세요",
        "start": "시작하기",
        "submit": "제출하기",
        "required": "필수",
        "required_missing": "필수 문항에 응답해 주세요.",
        "thanks_title": "응답해 주셔서 감사합니다",
        "thanks_body": "소중한 의견은 학생 지원 개선에 활용됩니다.",
        "already": "이미 응답을 제출하셨습니다. 감사합니다.",
        "closed": "설문이 마감되었거나 아직 시작되지 않았습니다.",
        "notfound": "설문을 찾을 수 없습니다. 링크를 다시 확인해 주세요.",
        "consent_title": "개인정보 수집·이용 안내",
        "consent_agree": "위 내용을 읽었으며 개인정보 수집·이용에 동의합니다.",
        "consent_required": "개인정보 수집·이용에 동의해야 응답할 수 있습니다.",
        "consent_body": "수집 항목: 학번, 이름, 학과, 학년, 이메일(명단 기준) 및 설문 응답 / 목적: 학생 의견 수렴과 지원 개선 / 보유 기간: 설문 마감 후 {days}일. 동의를 거부할 수 있으며, 거부 시 이 설문에 응답할 수 없습니다.",
        "anon_note": "이 설문은 익명으로 처리되어 응답 내용이 개인과 연결되지 않습니다.",
        "scale_low": "전혀 그렇지 않다",
        "scale_high": "매우 그렇다",
        "select_many": "해당하는 것을 모두 고르세요",
        "progress": "문항",
    },
    "en": {
        "choose_lang": "Choose your language",
        "start": "Start",
        "submit": "Submit",
        "required": "Required",
        "required_missing": "Please answer all required questions.",
        "thanks_title": "Thank you for your response",
        "thanks_body": "Your feedback will be used to improve student support.",
        "already": "You have already submitted a response. Thank you.",
        "closed": "This survey is closed or has not started yet.",
        "notfound": "Survey not found. Please check the link.",
        "consent_title": "Consent to the collection and use of personal information",
        "consent_agree": "I have read the above and agree to the collection and use of my personal information.",
        "consent_required": "You must agree to the collection and use of personal information to respond.",
        "consent_body": "Items: student ID, name, department, year, email (from the roster) and survey answers / Purpose: collecting student feedback to improve support / Retention: {days} days after the survey closes. You may refuse, but you will not be able to respond to this survey.",
        "anon_note": "This survey is anonymous. Your answers are not linked to you.",
        "scale_low": "Strongly disagree",
        "scale_high": "Strongly agree",
        "select_many": "Select all that apply",
        "progress": "Question",
    },
    "zh": {
        "choose_lang": "请选择语言",
        "start": "开始",
        "submit": "提交",
        "required": "必填",
        "required_missing": "请回答所有必填问题。",
        "thanks_title": "感谢您的参与",
        "thanks_body": "您的宝贵意见将用于改善学生支援工作。",
        "already": "您已提交过答卷，谢谢。",
        "closed": "问卷已结束或尚未开始。",
        "notfound": "找不到该问卷，请确认链接。",
        "consent_title": "个人信息收集与使用说明",
        "consent_agree": "我已阅读上述内容，同意收集和使用个人信息。",
        "consent_required": "需同意收集和使用个人信息后才能作答。",
        "consent_body": "收集项目：学号、姓名、院系、年级、电子邮箱（名单信息）及问卷答案 / 目的：收集学生意见、改善支援 / 保存期限：问卷结束后{days}天。您可以拒绝，但拒绝后无法参与本问卷。",
        "anon_note": "本问卷为匿名问卷，答案不会与个人身份关联。",
        "scale_low": "非常不同意",
        "scale_high": "非常同意",
        "select_many": "可多选",
        "progress": "问题",
    },
    "vi": {
        "choose_lang": "Chọn ngôn ngữ",
        "start": "Bắt đầu",
        "submit": "Gửi",
        "required": "Bắt buộc",
        "required_missing": "Vui lòng trả lời tất cả các câu hỏi bắt buộc.",
        "thanks_title": "Cảm ơn bạn đã tham gia",
        "thanks_body": "Ý kiến của bạn sẽ được dùng để cải thiện hỗ trợ sinh viên.",
        "already": "Bạn đã gửi câu trả lời. Xin cảm ơn.",
        "closed": "Khảo sát đã kết thúc hoặc chưa bắt đầu.",
        "notfound": "Không tìm thấy khảo sát. Vui lòng kiểm tra lại đường dẫn.",
        "consent_title": "Thông báo thu thập và sử dụng thông tin cá nhân",
        "consent_agree": "Tôi đã đọc nội dung trên và đồng ý cho thu thập, sử dụng thông tin cá nhân.",
        "consent_required": "Bạn cần đồng ý thu thập và sử dụng thông tin cá nhân để trả lời.",
        "consent_body": "Thông tin thu thập: mã sinh viên, họ tên, khoa, năm học, email (theo danh sách) và câu trả lời / Mục đích: lấy ý kiến sinh viên để cải thiện hỗ trợ / Thời gian lưu: {days} ngày sau khi khảo sát kết thúc. Bạn có quyền từ chối, nhưng sẽ không thể tham gia khảo sát này.",
        "anon_note": "Khảo sát này ẩn danh. Câu trả lời không được liên kết với cá nhân bạn.",
        "scale_low": "Hoàn toàn không đồng ý",
        "scale_high": "Hoàn toàn đồng ý",
        "select_many": "Chọn tất cả các mục phù hợp",
        "progress": "Câu",
    },
    "uz": {
        "choose_lang": "Tilni tanlang",
        "start": "Boshlash",
        "submit": "Yuborish",
        "required": "Majburiy",
        "required_missing": "Iltimos, barcha majburiy savollarga javob bering.",
        "thanks_title": "Javobingiz uchun rahmat",
        "thanks_body": "Fikringiz talabalarga yordamni yaxshilash uchun foydalaniladi.",
        "already": "Siz allaqachon javob yuborgansiz. Rahmat.",
        "closed": "So‘rovnoma yakunlangan yoki hali boshlanmagan.",
        "notfound": "So‘rovnoma topilmadi. Havolani tekshiring.",
        "consent_title": "Shaxsiy ma’lumotlarni yig‘ish va foydalanish haqida",
        "consent_agree": "Yuqoridagilarni o‘qidim va shaxsiy ma’lumotlarimni yig‘ish hamda foydalanishga roziman.",
        "consent_required": "Javob berish uchun shaxsiy ma’lumotlardan foydalanishga rozilik kerak.",
        "consent_body": "Yig‘iladigan ma’lumotlar: talaba raqami, ism, fakultet, kurs, elektron pochta (ro‘yxat bo‘yicha) va javoblar / Maqsad: talabalar fikrini o‘rganish va yordamni yaxshilash / Saqlash muddati: so‘rovnoma tugaganidan keyin {days} kun. Rad etishingiz mumkin, lekin bu holda so‘rovnomada qatnasha olmaysiz.",
        "anon_note": "Bu so‘rovnoma anonim. Javoblaringiz shaxsingiz bilan bog‘lanmaydi.",
        "scale_low": "Mutlaqo qo‘shilmayman",
        "scale_high": "To‘liq qo‘shilaman",
        "select_many": "Mos keladiganlarning barchasini tanlang",
        "progress": "Savol",
    },
    "mn": {
        "choose_lang": "Хэлээ сонгоно уу",
        "start": "Эхлэх",
        "submit": "Илгээх",
        "required": "Заавал",
        "required_missing": "Заавал хариулах асуултуудад хариулна уу.",
        "thanks_title": "Хариулсанд баярлалаа",
        "thanks_body": "Таны санал оюутны дэмжлэгийг сайжруулахад ашиглагдана.",
        "already": "Та хариултаа илгээсэн байна. Баярлалаа.",
        "closed": "Судалгаа дууссан эсвэл хараахан эхлээгүй байна.",
        "notfound": "Судалгаа олдсонгүй. Холбоосоо шалгана уу.",
        "consent_title": "Хувийн мэдээлэл цуглуулах, ашиглах тухай",
        "consent_agree": "Дээрх мэдээллийг уншсан бөгөөд хувийн мэдээллээ цуглуулах, ашиглахыг зөвшөөрч байна.",
        "consent_required": "Хариулахын тулд хувийн мэдээлэл ашиглахыг зөвшөөрөх шаардлагатай.",
        "consent_body": "Цуглуулах мэдээлэл: оюутны дугаар, нэр, тэнхим, курс, имэйл (жагсаалтын дагуу) болон хариулт / Зорилго: оюутны санал авч дэмжлэгийг сайжруулах / Хадгалах хугацаа: судалгаа дууссанаас хойш {days} хоног. Татгалзах эрхтэй боловч энэ тохиолдолд судалгаанд оролцох боломжгүй.",
        "anon_note": "Энэ судалгаа нэргүй бөгөөд таны хариулт хувь хүнтэй холбогдохгүй.",
        "scale_low": "Огт санал нийлэхгүй",
        "scale_high": "Бүрэн санал нийлнэ",
        "select_many": "Тохирох бүгдийг сонгоно уу",
        "progress": "Асуулт",
    },
    "ja": {
        "choose_lang": "言語を選択してください",
        "start": "開始",
        "submit": "送信",
        "required": "必須",
        "required_missing": "必須の質問に回答してください。",
        "thanks_title": "ご回答ありがとうございました",
        "thanks_body": "いただいたご意見は学生支援の改善に活用されます。",
        "already": "すでに回答済みです。ありがとうございました。",
        "closed": "このアンケートは終了したか、まだ開始されていません。",
        "notfound": "アンケートが見つかりません。リンクをご確認ください。",
        "consent_title": "個人情報の収集・利用について",
        "consent_agree": "上記を読み、個人情報の収集・利用に同意します。",
        "consent_required": "回答するには個人情報の収集・利用への同意が必要です。",
        "consent_body": "収集項目：学籍番号、氏名、学科、学年、メール（名簿に基づく）および回答内容 / 目的：学生の意見収集と支援の改善 / 保有期間：アンケート終了後{days}日。同意を拒否できますが、その場合はこのアンケートに回答できません。",
        "anon_note": "このアンケートは匿名で処理され、回答は個人と結び付けられません。",
        "scale_low": "全くそう思わない",
        "scale_high": "とてもそう思う",
        "select_many": "当てはまるものをすべて選択",
        "progress": "質問",
    },
    "ar": {
        "choose_lang": "اختر لغتك",
        "start": "ابدأ",
        "submit": "إرسال",
        "required": "إلزامي",
        "required_missing": "يرجى الإجابة عن جميع الأسئلة الإلزامية.",
        "thanks_title": "شكرًا لك على مشاركتك",
        "thanks_body": "ستُستخدم آراؤك لتحسين خدمات دعم الطلاب.",
        "already": "لقد أرسلت إجابتك بالفعل. شكرًا لك.",
        "closed": "هذا الاستبيان مغلق أو لم يبدأ بعد.",
        "notfound": "لم يتم العثور على الاستبيان. يرجى التحقق من الرابط.",
        "consent_title": "الموافقة على جمع البيانات الشخصية واستخدامها",
        "consent_agree": "قرأت ما ورد أعلاه وأوافق على جمع بياناتي الشخصية واستخدامها.",
        "consent_required": "يجب الموافقة على جمع البيانات الشخصية واستخدامها للمشاركة في الاستبيان.",
        "consent_body": "البيانات: الرقم الجامعي، الاسم، القسم، السنة الدراسية، البريد الإلكتروني (من قائمة الطلاب) وإجابات الاستبيان / الغرض: جمع آراء الطلاب لتحسين الدعم / مدة الاحتفاظ: {days} يومًا بعد إغلاق الاستبيان. يحق لك الرفض، لكن لن تتمكن حينها من المشاركة في هذا الاستبيان.",
        "anon_note": "هذا الاستبيان مجهول الهوية، ولا ترتبط إجاباتك بشخصك.",
        "scale_low": "لا أوافق إطلاقًا",
        "scale_high": "أوافق بشدة",
        "select_many": "اختر كل ما ينطبق",
        "progress": "سؤال",
    },
}


def t(lang: str, key: str, **kw) -> str:
    table = UI.get(lang) or UI["en"]
    s = table.get(key) or UI["en"].get(key) or UI["ko"][key]
    return s.format(**kw) if kw else s


def pick(i18n: dict, lang: str, fallback_order=None) -> str:
    """{언어코드: 문자열}에서 lang 값을 고르고, 비어 있으면 대체 언어를 쓴다.
    외국어 화면은 영어 → 한국어 순으로, 한국어 화면은 한국어 → 영어 순으로 대신 보여 준다."""
    if fallback_order is None:
        fallback_order = ("ko", "en") if lang == "ko" else ("en", "ko")
    if not isinstance(i18n, dict):
        return str(i18n or "")
    if i18n.get(lang):
        return i18n[lang]
    for fb in fallback_order:
        if i18n.get(fb):
            return i18n[fb]
    for v in i18n.values():
        if v:
            return v
    return ""
