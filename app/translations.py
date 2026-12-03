"""서식·자주 쓰는 문항의 다국어 번역 (영어 문구를 열쇠로 찾는다).

순서: 중국어, 베트남어, 우즈베크어, 몽골어, 일본어, 아랍어, 러시아어.
※ 한국어·영어 외 번역은 초안이다. 협의회 실무자 TF와 유학생 도우미의 검수를 거쳐 확정한다.
담당자가 직접 고친 번역은 덮어쓰지 않는다(빈 칸만 채운다).
"""

ORDER = ("zh", "vi", "uz", "mn", "ja", "ar", "ru")

_T = {
    # ── 설문 제목
    "Program Satisfaction Survey": (
        "项目参与满意度调查", "Khảo sát mức độ hài lòng về chương trình", "Dastur ishtirokidan qoniqish soʻrovnomasi",
        "Хөтөлбөрийн сэтгэл ханамжийн судалгаа", "プログラム参加満足度調査", "استبيان الرضا عن البرنامج",
        "Опрос об удовлетворённости программой"),
    "Campus Life Satisfaction Survey": (
        "校园生活满意度调查", "Khảo sát mức độ hài lòng về đời sống học đường", "Talabalik hayotidan qoniqish soʻrovnomasi",
        "Сургуулийн амьдралын сэтгэл ханамжийн судалгаа", "学生生活満足度調査", "استبيان الرضا عن الحياة الجامعية",
        "Опрос об удовлетворённости студенческой жизнью"),
    "Freshman Orientation Satisfaction Survey": (
        "新生入学说明会满意度调查", "Khảo sát mức độ hài lòng về buổi định hướng tân sinh viên",
        "Birinchi kurs talabalari uchun orientatsiyadan qoniqish soʻrovnomasi",
        "Шинэ оюутны танилцуулга хөтөлбөрийн сэтгэл ханамжийн судалгаа", "新入生オリエンテーション満足度調査",
        "استبيان الرضا عن البرنامج التعريفي للطلاب الجدد", "Опрос об удовлетворённости ориентацией для первокурсников"),
    "International Student Life & Study Survey": (
        "外国留学生生活与学习满意度调查", "Khảo sát mức độ hài lòng về đời sống và học tập của du học sinh",
        "Xorijiy talabalarning hayoti va oʻqishidan qoniqish soʻrovnomasi",
        "Гадаад оюутны амьдрал, сургалтын сэтгэл ханамжийн судалгаа", "留学生の生活・学業満足度調査",
        "استبيان الرضا عن الحياة والدراسة للطلاب الدوليين", "Опрос иностранных студентов о жизни и учёбе"),
    "Course Satisfaction Survey": (
        "课程满意度调查", "Khảo sát mức độ hài lòng về môn học", "Fandan qoniqish soʻrovnomasi",
        "Хичээлийн сэтгэл ханамжийн судалгаа", "授業満足度調査", "استبيان الرضا عن المقرر الدراسي",
        "Опрос об удовлетворённости курсом"),
    "Student Program Needs Survey": (
        "学生项目需求调查", "Khảo sát nhu cầu chương trình của sinh viên", "Talabalar dasturlariga ehtiyoj soʻrovnomasi",
        "Оюутны хөтөлбөрийн хэрэгцээний судалгаа", "学生プログラム需要調査", "استبيان احتياجات الطلاب من البرامج",
        "Опрос о потребностях студентов в программах"),

    # ── 프로그램·행사 만족도
    "Overall, I am satisfied with this program.": (
        "总体而言，我对本项目感到满意。", "Nhìn chung, tôi hài lòng với chương trình này.",
        "Umuman olganda, men bu dasturdan mamnunman.", "Ерөнхийдөө энэ хөтөлбөрт сэтгэл хангалуун байна.",
        "全体的に、このプログラムに満足している。", "بشكل عام، أنا راضٍ عن هذا البرنامج.",
        "В целом я доволен(-льна) этой программой."),
    "The content was useful to me.": (
        "内容对我有帮助。", "Nội dung hữu ích đối với tôi.", "Mazmuni men uchun foydali boʻldi.",
        "Агуулга нь надад хэрэгтэй байсан.", "内容は自分にとって有益だった。", "كان المحتوى مفيدًا لي.",
        "Содержание было для меня полезным."),
    "The schedule and venue were appropriate.": (
        "日程和地点安排合适。", "Thời gian và địa điểm tổ chức phù hợp.", "Jadval va joy mos edi.",
        "Хуваарь, байршил тохиромжтой байсан.", "日程や会場などの運営は適切だった。", "كان الجدول الزمني والمكان مناسبين.",
        "Расписание и место проведения были удобными."),
    "I would join a similar program again.": (
        "如有类似项目，我愿意再次参加。", "Nếu có chương trình tương tự, tôi muốn tham gia lại.",
        "Shunga oʻxshash dastur boʻlsa, yana qatnashmoqchiman.", "Ижил төстэй хөтөлбөр байвал дахин оролцмоор байна.",
        "同様のプログラムがあればまた参加したい。", "سأشارك مرة أخرى في برنامج مشابه.",
        "Я бы снова принял(-а) участие в подобной программе."),
    "How did you hear about this program?": (
        "您是如何得知本项目的？", "Bạn biết đến chương trình này qua đâu?", "Bu dastur haqida qayerdan bildingiz?",
        "Энэ хөтөлбөрийн талаар хаанаас мэдсэн бэ?", "このプログラムをどのように知りましたか？",
        "كيف علمت بهذا البرنامج؟", "Как вы узнали об этой программе?"),
    "School email / text": (
        "学校邮件/短信", "Email / tin nhắn của trường", "Universitet e-pochtasi / SMS", "Сургуулийн и-мэйл / мессеж",
        "大学のメール・SMS", "بريد الجامعة / رسالة نصية", "Письмо / SMS от университета"),
    "University website / LMS": (
        "学校网站/LMS", "Trang web trường / LMS", "Universitet sayti / LMS", "Сургуулийн вэбсайт / LMS",
        "大学ホームページ・LMS", "موقع الجامعة / نظام إدارة التعلم", "Сайт университета / LMS"),
    "Social media / group chat": (
        "社交媒体/群聊", "Mạng xã hội / nhóm chat", "Ijtimoiy tarmoq / guruh chati", "Сошиал медиа / группын чат",
        "SNS・グループチャット", "وسائل التواصل / محادثة جماعية", "Соцсети / групповой чат"),
    "Friends / seniors": (
        "朋友/学长学姐", "Bạn bè / anh chị khóa trên", "Doʻstlar / yuqori kurs talabalari", "Найз / ахлах курсийнхан",
        "友人・先輩", "الأصدقاء / الطلاب الأقدم", "Друзья / старшекурсники"),
    "Professor / staff": (
        "教授/职员介绍", "Giảng viên / cán bộ", "Oʻqituvchi / xodim", "Багш / ажилтан",
        "教員・職員の案内", "الأستاذ / الموظفون", "Преподаватель / сотрудник"),
    "Other": ("其他", "Khác", "Boshqa", "Бусад", "その他", "أخرى", "Другое"),
    "What did you like? (optional)": (
        "请自由填写您满意的地方（选填）", "Bạn thích điều gì? (không bắt buộc)", "Nima sizga yoqdi? (ixtiyoriy)",
        "Юу таалагдсан бэ? (заавал биш)", "良かった点を自由に書いてください（任意）", "ما الذي أعجبك؟ (اختياري)",
        "Что вам понравилось? (необязательно)"),
    "What could be improved? (optional)": (
        "请自由填写需要改进的地方或建议（选填）", "Điều gì cần cải thiện? (không bắt buộc)",
        "Nimani yaxshilash mumkin? (ixtiyoriy)", "Юуг сайжруулах вэ? (заавал биш)",
        "改善点や要望を自由に書いてください（任意）", "ما الذي يمكن تحسينه؟ (اختياري)",
        "Что можно улучшить? (необязательно)"),

    # ── 학교생활 만족도
    "Overall, I am satisfied with my university life.": (
        "总体而言，我对大学生活感到满意。", "Nhìn chung, tôi hài lòng với đời sống đại học của mình.",
        "Umuman olganda, universitet hayotimdan mamnunman.", "Ерөнхийдөө их сургуулийн амьдралдаа сэтгэл хангалуун байна.",
        "全体的に、大学生活に満足している。", "بشكل عام، أنا راضٍ عن حياتي الجامعية.",
        "В целом я доволен(-льна) жизнью в университете."),
    "I am satisfied with the quality of classes.": (
        "我对课程质量感到满意。", "Tôi hài lòng với chất lượng giảng dạy.", "Darslar sifatidan mamnunman.",
        "Хичээлийн чанарт сэтгэл хангалуун байна.", "授業の質に満足している。", "أنا راضٍ عن جودة المحاضرات.",
        "Я доволен(-льна) качеством занятий."),
    "I am satisfied with administrative services (academic affairs, scholarships, etc.).": (
        "我对行政服务（教务、奖学金等）感到满意。", "Tôi hài lòng với dịch vụ hành chính (giáo vụ, học bổng, v.v.).",
        "Maʼmuriy xizmatlardan (oʻquv ishlari, stipendiya va h.k.) mamnunman.",
        "Захиргааны үйлчилгээнд (сургалт, тэтгэлэг гэх мэт) сэтгэл хангалуун байна.",
        "事務サービス（学務・奨学金など）に満足している。", "أنا راضٍ عن الخدمات الإدارية (الشؤون الأكاديمية، المنح، إلخ).",
        "Я доволен(-льна) административными услугами (учебный отдел, стипендии и т. д.)."),
    "I am satisfied with facilities such as the library and classrooms.": (
        "我对图书馆、教室等设施感到满意。", "Tôi hài lòng với cơ sở vật chất như thư viện và phòng học.",
        "Kutubxona va auditoriyalar kabi sharoitlardan mamnunman.",
        "Номын сан, анги танхим зэрэг байгууламжид сэтгэл хангалуун байна.",
        "図書館・教室などの施設に満足している。", "أنا راضٍ عن المرافق مثل المكتبة والقاعات الدراسية.",
        "Я доволен(-льна) библиотекой, аудиториями и другими помещениями."),
    "I would recommend this university to others.": (
        "我愿意向他人推荐本校。", "Tôi muốn giới thiệu trường này cho người khác.",
        "Bu universitetni boshqalarga tavsiya qilardim.", "Энэ их сургуулийг бусдад санал болгомоор байна.",
        "他の人にこの大学を勧めたい。", "أوصي الآخرين بهذه الجامعة.", "Я бы порекомендовал(-а) этот университет другим."),
    "Which area needs improvement the most?": (
        "哪个方面最需要改进？", "Lĩnh vực nào cần cải thiện nhất?", "Qaysi sohani birinchi navbatda yaxshilash kerak?",
        "Аль салбарыг хамгийн түрүүнд сайжруулах шаардлагатай вэ?", "最も改善が必要な分野はどれですか？",
        "ما المجال الذي يحتاج إلى التحسين أكثر من غيره؟", "Какая область больше всего нуждается в улучшении?"),
    "Classes / curriculum": (
        "课程/教学计划", "Giảng dạy / chương trình học", "Darslar / oʻquv dasturi", "Хичээл / сургалтын хөтөлбөр",
        "授業・教育課程", "المحاضرات / المنهج", "Занятия / учебная программа"),
    "Academic / administrative services": (
        "教务/行政服务", "Dịch vụ giáo vụ / hành chính", "Oʻquv / maʼmuriy xizmatlar", "Сургалт / захиргааны үйлчилгээ",
        "学務・事務サービス", "الخدمات الأكاديمية / الإدارية", "Учебные / административные услуги"),
    "Scholarships / tuition": (
        "奖学金/学费", "Học bổng / học phí", "Stipendiya / toʻlov-kontrakt", "Тэтгэлэг / сургалтын төлбөр",
        "奨学金・学費", "المنح / الرسوم الدراسية", "Стипендии / плата за обучение"),
    "Facilities / environment": (
        "设施/环境", "Cơ sở vật chất / môi trường", "Sharoit / muhit", "Байгууламж / орчин",
        "施設・環境", "المرافق / البيئة", "Помещения / среда"),
    "Career support": (
        "就业/职业发展支持", "Hỗ trợ hướng nghiệp / việc làm", "Kasbiy rivojlanish / ishga joylashish", "Мэргэжил / ажлын байрны дэмжлэг",
        "進路・就職支援", "دعم المسار المهني والتوظيف", "Поддержка в карьере и трудоустройстве"),
    "Dormitory / housing": (
        "宿舍/住宿", "Ký túc xá / nhà ở", "Yotoqxona / turar joy", "Дотуур байр / орон сууц",
        "寮・住まい", "السكن الجامعي / السكن", "Общежитие / жильё"),

    # ── 신입생 오리엔테이션
    "Overall, I am satisfied with the orientation.": (
        "总体而言，我对入学说明会感到满意。", "Nhìn chung, tôi hài lòng với buổi định hướng.",
        "Umuman olganda, orientatsiyadan mamnunman.", "Ерөнхийдөө танилцуулга хөтөлбөрт сэтгэл хангалуун байна.",
        "全体的に、オリエンテーションに満足している。", "بشكل عام، أنا راضٍ عن البرنامج التعريفي.",
        "В целом я доволен(-льна) ориентацией."),
    "I now understand course registration and academic rules.": (
        "我已了解选课和教务制度。", "Tôi đã hiểu về đăng ký môn học và quy chế học vụ.",
        "Endi fanlarga yozilish va oʻquv qoidalarini tushunaman.", "Хичээл сонголт, сургалтын журмыг ойлгосон.",
        "履修登録や学務制度を理解できた。", "أصبحت أفهم تسجيل المقررات واللوائح الأكاديمية.",
        "Теперь я понимаю запись на курсы и учебные правила."),
    "I received enough information about campus life.": (
        "我获得了足够的校园生活信息。", "Tôi đã nhận đủ thông tin cần thiết về đời sống trong trường.",
        "Talabalik hayoti haqida yetarli maʼlumot oldim.", "Сургуулийн амьдралд хэрэгтэй мэдээллийг хангалттай авсан.",
        "キャンパス生活に必要な情報を十分に得られた。", "حصلت على معلومات كافية عن الحياة الجامعية.",
        "Я получил(-а) достаточно информации о жизни в кампусе."),
    "Which session was most helpful?": (
        "哪个环节最有帮助？", "Phần nào hữu ích nhất?", "Qaysi qism eng foydali boʻldi?", "Аль хэсэг хамгийн хэрэгтэй байсан бэ?",
        "最も役に立ったプログラムはどれですか？", "أي جلسة كانت الأكثر فائدة؟", "Какая часть была самой полезной?"),
    "Academic guidance": (
        "教务说明", "Hướng dẫn học vụ", "Oʻquv yoʻriqnomasi", "Сургалтын зааварчилгаа",
        "学務案内", "الإرشاد الأكاديمي", "Учебная информация"),
    "Campus tour": (
        "校园参观", "Tham quan khuôn viên", "Kampus boʻylab sayohat", "Кампусын аялал",
        "キャンパスツアー", "جولة في الحرم الجامعي", "Экскурсия по кампусу"),
    "Talk with seniors": (
        "与学长学姐交流", "Giao lưu với anh chị khóa trên", "Yuqori kurs talabalari bilan suhbat", "Ахлах курсийнхантай ярилцах",
        "先輩との座談会", "حوار مع الطلاب الأقدم", "Встреча со старшекурсниками"),
    "Campus life & safety": (
        "生活与安全须知", "Hướng dẫn sinh hoạt & an toàn", "Hayot va xavfsizlik yoʻriqnomasi", "Амьдрал ба аюулгүй байдлын заавар",
        "生活・安全案内", "الحياة الجامعية والسلامة", "Жизнь в кампусе и безопасность"),
    "Is there anything else you want to know? (optional)": (
        "还有什么想了解的吗？（选填）", "Bạn còn muốn biết thêm điều gì không? (không bắt buộc)",
        "Yana nimani bilmoqchisiz? (ixtiyoriy)", "Өөр мэдэхийг хүссэн зүйл байна уу? (заавал биш)",
        "もっと知りたいことがあれば書いてください（任意）", "هل هناك شيء آخر تريد معرفته؟ (اختياري)",
        "Что ещё вы хотели бы узнать? (необязательно)"),

    # ── 외국인 유학생
    "Overall, I am satisfied with my life at this university.": (
        "总体而言，我对在本校的生活感到满意。", "Nhìn chung, tôi hài lòng với cuộc sống tại trường này.",
        "Umuman olganda, ushbu universitetdagi hayotimdan mamnunman.",
        "Ерөнхийдөө энэ их сургууль дахь амьдралдаа сэтгэл хангалуун байна.",
        "全体的に、この大学での生活に満足している。", "بشكل عام، أنا راضٍ عن حياتي في هذه الجامعة.",
        "В целом я доволен(-льна) жизнью в этом университете."),
    "I have no difficulty understanding classes.": (
        "我理解课程内容没有困难。", "Tôi không gặp khó khăn khi hiểu bài giảng.", "Darslarni tushunishda qiynalmayman.",
        "Хичээлийг ойлгоход бэрхшээл байхгүй.", "授業の内容を理解するのに困難はない。", "لا أجد صعوبة في فهم المحاضرات.",
        "Мне несложно понимать занятия."),
    "How would you rate your Korean?": (
        "您的韩语水平如何？", "Trình độ tiếng Hàn của bạn ở mức nào?", "Koreys tilini qay darajada bilasiz?",
        "Таны солонгос хэлний түвшин ямар вэ?", "自分の韓国語力はどの程度ですか？", "كيف تقيّم مستواك في اللغة الكورية؟",
        "Как вы оцениваете свой уровень корейского языка?"),
    "Beginner": ("初级", "Sơ cấp", "Boshlangʻich", "Анхан", "初級", "مبتدئ", "Начальный"),
    "Intermediate": ("中级", "Trung cấp", "Oʻrta", "Дунд", "中級", "متوسط", "Средний"),
    "Advanced": ("高级", "Cao cấp", "Yuqori", "Ахисан", "上級", "متقدم", "Продвинутый"),
    "Select all the support you need.": (
        "请选择您最需要的所有支持", "Hãy chọn tất cả các hỗ trợ bạn cần.", "Sizga kerakli barcha yordam turlarini tanlang.",
        "Танд хэрэгтэй бүх дэмжлэгийг сонгоно уу.", "最も必要な支援をすべて選んでください。", "اختر كل أنواع الدعم التي تحتاجها.",
        "Выберите всю необходимую вам поддержку."),
    "Korean language learning": (
        "韩语学习", "Học tiếng Hàn", "Koreys tilini oʻrganish", "Солонгос хэл сурах",
        "韓国語学習", "تعلّم اللغة الكورية", "Изучение корейского языка"),
    "Academic counseling": (
        "学业咨询", "Tư vấn học tập", "Oʻquv maslahati", "Сургалтын зөвлөгөө",
        "学業相談", "الإرشاد الأكاديمي", "Консультации по учёбе"),
    "Career / jobs": (
        "就业/职业", "Việc làm / định hướng nghề nghiệp", "Ish / kasb", "Ажил / мэргэжил",
        "就職・進路", "الوظائف / المسار المهني", "Работа / карьера"),
    "Housing": ("住宿", "Nhà ở", "Turar joy", "Орон байр", "住まい", "السكن", "Жильё"),
    "Health / insurance": (
        "健康/保险", "Sức khỏe / bảo hiểm", "Sogʻliq / sugʻurta", "Эрүүл мэнд / даатгал",
        "健康・保険", "الصحة / التأمين", "Здоровье / страховка"),
    "Visa / immigration": (
        "签证/居留", "Thị thực / cư trú", "Viza / yashash", "Виз / оршин суух",
        "ビザ・在留", "التأشيرة / الإقامة", "Виза / пребывание"),
    "Select all the difficulties you face.": (
        "请选择您在生活中遇到的所有困难", "Hãy chọn tất cả những khó khăn bạn gặp phải.",
        "Duch kelayotgan barcha qiyinchiliklarni tanlang.", "Таны тулгардаг бүх бэрхшээлийг сонгоно уу.",
        "生活で困っていることをすべて選んでください。", "اختر كل الصعوبات التي تواجهها.", "Выберите все трудности, с которыми вы сталкиваетесь."),
    "Language": ("语言", "Ngôn ngữ", "Til", "Хэл", "言語", "اللغة", "Язык"),
    "Finances": ("经济负担", "Gánh nặng tài chính", "Moliyaviy qiyinchilik", "Санхүүгийн дарамт", "経済的負担", "الأعباء المالية", "Финансы"),
    "Making friends": ("交朋友", "Kết bạn", "Doʻst orttirish", "Найз нөхөдтэй болох", "友達作り", "تكوين الصداقات", "Поиск друзей"),
    "Cultural differences": ("文化差异", "Khác biệt văn hóa", "Madaniy farqlar", "Соёлын ялгаа", "文化の違い", "الاختلافات الثقافية", "Культурные различия"),

    # ── 수업 만족도
    "The course goals and content were clear.": (
        "课程目标和内容明确。", "Mục tiêu và nội dung môn học rõ ràng.", "Fan maqsadi va mazmuni aniq edi.",
        "Хичээлийн зорилго, агуулга тодорхой байсан.", "授業の目標と内容が明確だった。", "كانت أهداف المقرر ومحتواه واضحة.",
        "Цели и содержание курса были понятны."),
    "I could understand the course content well.": (
        "我能很好地理解课程内容。", "Tôi có thể hiểu rõ nội dung môn học.", "Fan mazmunini yaxshi tushuna oldim.",
        "Хичээлийн агуулгыг сайн ойлгож чадсан.", "授業の内容をよく理解できた。", "تمكنت من فهم محتوى المقرر جيدًا.",
        "Я хорошо понимал(-а) содержание курса."),
    "Feedback on questions and assignments was sufficient.": (
        "对提问和作业的反馈充分。", "Phản hồi cho câu hỏi và bài tập là đầy đủ.", "Savollar va topshiriqlarga fikr-mulohaza yetarli edi.",
        "Асуулт, даалгаварт өгсөн санал хангалттай байсан.", "質問や課題へのフィードバックは十分だった。",
        "كانت التغذية الراجعة على الأسئلة والواجبات كافية.", "Обратная связь по вопросам и заданиям была достаточной."),
    "Assignments and grading were appropriate.": (
        "作业和评分方式合适。", "Bài tập và cách đánh giá phù hợp.", "Topshiriqlar va baholash usuli mos edi.",
        "Даалгавар, үнэлгээний арга тохиромжтой байсан.", "課題と評価方法は適切だった。", "كانت الواجبات وطريقة التقييم مناسبة.",
        "Задания и система оценивания были адекватными."),
    "Overall, I am satisfied with this course.": (
        "总体而言，我对这门课感到满意。", "Nhìn chung, tôi hài lòng với môn học này.", "Umuman olganda, bu fandan mamnunman.",
        "Ерөнхийдөө энэ хичээлд сэтгэл хангалуун байна.", "全体的に、この授業に満足している。", "بشكل عام، أنا راضٍ عن هذا المقرر.",
        "В целом я доволен(-льна) этим курсом."),

    # ── 수요 조사
    "Select all programs you would like to join.": (
        "请选择您想参加的所有项目", "Hãy chọn tất cả các chương trình bạn muốn tham gia.",
        "Qatnashmoqchi boʻlgan barcha dasturlarni tanlang.", "Оролцохыг хүсэж буй бүх хөтөлбөрөө сонгоно уу.",
        "参加したいプログラムをすべて選んでください。", "اختر كل البرامج التي ترغب في المشاركة فيها.",
        "Выберите все программы, в которых хотели бы участвовать."),
    "Career lectures": ("就业讲座", "Chuyên đề việc làm", "Kasbga oid maʼruzalar", "Ажил мэргэжлийн лекц", "就職特講", "محاضرات مهنية", "Лекции о карьере"),
    "Language classes": ("语言课程", "Lớp ngoại ngữ", "Til kurslari", "Хэлний сургалт", "語学講座", "دورات لغوية", "Языковые курсы"),
    "Mentoring": ("导师辅导", "Cố vấn (mentoring)", "Mentorlik", "Зөвлөгч (менторинг)", "メンタリング", "الإرشاد", "Наставничество"),
    "Cultural activities": ("文化体验", "Trải nghiệm văn hóa", "Madaniy tadbirlar", "Соёлын арга хэмжээ", "文化体験", "أنشطة ثقافية", "Культурные мероприятия"),
    "Study skills workshop": ("学习方法工作坊", "Hội thảo phương pháp học tập", "Oʻqish usullari boʻyicha seminar", "Сурах арга зүйн сургалт", "学習法ワークショップ", "ورشة مهارات الدراسة", "Семинар по навыкам учёбы"),
    "Volunteering": ("志愿服务", "Hoạt động tình nguyện", "Koʻngillilik", "Сайн дурын ажил", "ボランティア活動", "التطوع", "Волонтёрство"),
    "Which time works best for you?": (
        "您最方便的时间段是？", "Khung giờ nào thuận tiện nhất với bạn?", "Sizga qaysi vaqt eng qulay?",
        "Танд аль цаг хамгийн тохиромжтой вэ?", "最も都合のよい時間帯はいつですか？", "ما الوقت الأنسب لك؟",
        "Какое время вам удобнее всего?"),
    "Weekday mornings": ("工作日上午", "Buổi sáng ngày thường", "Ish kunlari ertalab", "Ажлын өдрийн өглөө", "平日午前", "صباح أيام الأسبوع", "Будни, утро"),
    "Weekday afternoons": ("工作日下午", "Buổi chiều ngày thường", "Ish kunlari tushdan keyin", "Ажлын өдрийн үдээс хойш", "平日午後", "بعد ظهر أيام الأسبوع", "Будни, день"),
    "Weekday evenings": ("工作日晚上", "Buổi tối ngày thường", "Ish kunlari kechqurun", "Ажлын өдрийн орой", "平日夜", "مساء أيام الأسبوع", "Будни, вечер"),
    "Weekends": ("周末", "Cuối tuần", "Dam olish kunlari", "Амралтын өдөр", "週末", "عطلة نهاية الأسبوع", "Выходные"),
    "Which format do you prefer?": (
        "您更喜欢哪种进行方式？", "Bạn thích hình thức tổ chức nào?", "Qaysi shaklni afzal koʻrasiz?",
        "Ямар хэлбэрийг илүүд үздэг вэ?", "希望する実施方法はどれですか？", "ما الصيغة التي تفضلها؟",
        "Какой формат вы предпочитаете?"),
    "In person": ("线下", "Trực tiếp", "Yuzma-yuz", "Танхимаар", "対面", "حضوريًا", "Очно"),
    "Online": ("线上", "Trực tuyến", "Onlayn", "Онлайн", "オンライン", "عبر الإنترنت", "Онлайн"),
    "Hybrid": ("线上线下结合", "Kết hợp trực tiếp và trực tuyến", "Aralash", "Хосолсон", "対面・オンライン併用", "مدمج", "Смешанный"),
    "Any program suggestions? (optional)": (
        "如有希望开设的项目，请提出建议（选填）", "Bạn có đề xuất chương trình nào không? (không bắt buộc)",
        "Dastur boʻyicha takliflaringiz bormi? (ixtiyoriy)", "Хөтөлбөрийн санал байна уу? (заавал биш)",
        "希望するプログラムがあれば提案してください（任意）", "هل لديك اقتراحات لبرامج؟ (اختياري)",
        "Есть ли у вас предложения по программам? (необязательно)"),

    # ── 자주 쓰는 문항
    "Overall, I am satisfied.": (
        "总体而言，我感到满意。", "Nhìn chung, tôi hài lòng.", "Umuman olganda, mamnunman.", "Ерөнхийдөө сэтгэл хангалуун байна.",
        "全体的に満足している。", "بشكل عام، أنا راضٍ.", "В целом я доволен(-льна)."),
    "I would recommend this to other students.": (
        "我愿意向其他同学推荐。", "Tôi muốn giới thiệu cho các sinh viên khác.", "Buni boshqa talabalarga tavsiya qilardim.",
        "Бусад оюутанд санал болгомоор байна.", "他の学生に勧めたい。", "أوصي الطلاب الآخرين بذلك.",
        "Я бы порекомендовал(-а) это другим студентам."),
    "I would participate again.": (
        "我愿意再次参加。", "Tôi muốn tham gia lại.", "Yana qatnashmoqchiman.", "Дахин оролцмоор байна.",
        "また参加したい。", "سأشارك مرة أخرى.", "Я бы принял(-а) участие снова."),
    "It was useful to me.": (
        "对我有帮助。", "Điều này hữu ích đối với tôi.", "Bu men uchun foydali boʻldi.", "Надад хэрэгтэй байсан.",
        "自分にとって有益だった。", "كان ذلك مفيدًا لي.", "Это было мне полезно."),
    "What year are you in?": (
        "请选择您的年级", "Bạn đang là sinh viên năm mấy?", "Nechanchi kursda oʻqiysiz?", "Хэддүгээр курст сурдаг вэ?",
        "学年を選んでください", "في أي سنة دراسية أنت؟", "На каком вы курсе?"),
    "1st year": ("大一", "Năm 1", "1-kurs", "1-р курс", "1年", "السنة الأولى", "1 курс"),
    "2nd year": ("大二", "Năm 2", "2-kurs", "2-р курс", "2年", "السنة الثانية", "2 курс"),
    "3rd year": ("大三", "Năm 3", "3-kurs", "3-р курс", "3年", "السنة الثالثة", "3 курс"),
    "4th year or above": ("大四及以上", "Năm 4 trở lên", "4-kurs va undan yuqori", "4-р курс ба түүнээс дээш", "4年以上", "السنة الرابعة فما فوق", "4 курс и старше"),
    "Graduate school": ("研究生院", "Sau đại học", "Magistratura / doktorantura", "Магистр, доктор", "大学院", "الدراسات العليا", "Магистратура / аспирантура"),
}

TR = {en: dict(zip(ORDER, v)) for en, v in _T.items()}


def complete(text: dict) -> dict:
    """{'ko':..,'en':..} 에 빠진 언어 번역을 채운 새 dict (이미 있는 값은 그대로)."""
    out = dict(text)
    found = TR.get((text.get("en") or "").strip()) or TR.get(KO_TO_EN.get((text.get("ko") or "").strip(), ""))
    if found:
        if not out.get("en"):
            out["en"] = KO_TO_EN.get((text.get("ko") or "").strip(), "")
        for lang, v in found.items():
            if not (out.get(lang) or "").strip():
                out[lang] = v
    return out


KO_TO_EN: dict = {}  # presets.py가 채운다 (한국어 문구 → 영어 문구)
