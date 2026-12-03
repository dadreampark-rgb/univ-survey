"""설문 서식(템플릿)과 자주 쓰는 문항 모음.

새 설문을 빈 종이에서 시작하지 않도록, 대학에서 자주 하는 설문의 뼈대를 제공한다.
문구는 한국어·영어만 넣는다(다른 언어는 담당자가 번역해 넣거나 비워 두면 한국어·영어가 대신 보인다).
"""


def _q(qtype, ko, en, options=None, required=True, points=5):
    return {"qtype": qtype, "text": {"ko": ko, "en": en},
            "options": [{"ko": k, "en": e} for k, e in (options or [])],
            "required": required, "scale_points": points}


def _scale(ko, en, required=True):
    return _q("scale", ko, en, required=required)


def _long(ko, en):
    return _q("long", ko, en, required=False)


GOOD = _long("좋았던 점을 자유롭게 적어 주세요", "What did you like? (optional)")
BETTER = _long("개선할 점이나 바라는 점을 자유롭게 적어 주세요", "What could be improved? (optional)")
CHANNEL = _q("single", "이 프로그램을 어떻게 알게 되었습니까?", "How did you hear about this program?",
             [("학교 메일·문자", "School email / text"), ("학교 홈페이지·LMS", "University website / LMS"),
              ("SNS·단체 대화방", "Social media / group chat"), ("친구·선배", "Friends / seniors"),
              ("교수·직원 안내", "Professor / staff"), ("기타", "Other")])

PRESETS = {
    "blank": {
        "color": "slate", "icon": "plus",
        "name": "빈 설문", "desc": "문항 없이 처음부터 직접 만듭니다.",
        "title": "", "mode": "roster", "languages": [], "questions": [],
    },
    "event": {
        "color": "indigo", "icon": "star",
        "name": "프로그램·행사 만족도", "desc": "특강, 캠프, 문화 체험 등 행사가 끝난 뒤 만족도를 묻습니다.",
        "title": "프로그램 참여 만족도 조사", "mode": "public", "languages": [],
        "questions": [
            _scale("전반적으로 이 프로그램에 만족한다", "Overall, I am satisfied with this program."),
            _scale("프로그램 내용이 나에게 유익했다", "The content was useful to me."),
            _scale("일정·장소 등 운영이 적절했다", "The schedule and venue were appropriate."),
            _scale("비슷한 프로그램이 있으면 다시 참여하고 싶다", "I would join a similar program again."),
            CHANNEL, GOOD, BETTER,
        ],
    },
    "campus": {
        "color": "teal", "icon": "school",
        "name": "학교생활 만족도", "desc": "수업·행정·시설 등 학교생활 전반의 만족도를 학기마다 조사합니다.",
        "title": "학교생활 만족도 조사", "mode": "roster_anon", "languages": [],
        "questions": [
            _scale("전반적으로 우리 대학 생활에 만족한다", "Overall, I am satisfied with my university life."),
            _scale("수업의 질에 만족한다", "I am satisfied with the quality of classes."),
            _scale("행정 서비스(학사·장학 등)에 만족한다", "I am satisfied with administrative services (academic affairs, scholarships, etc.)."),
            _scale("도서관·강의실 등 시설에 만족한다", "I am satisfied with facilities such as the library and classrooms."),
            _scale("다른 사람에게 우리 대학을 추천하고 싶다", "I would recommend this university to others."),
            _q("single", "가장 먼저 개선되어야 할 분야는 무엇입니까?", "Which area needs improvement the most?",
               [("수업·교육과정", "Classes / curriculum"), ("학사·행정 서비스", "Academic / administrative services"),
                ("장학·학비", "Scholarships / tuition"), ("시설·환경", "Facilities / environment"),
                ("진로·취업 지원", "Career support"), ("기숙사·주거", "Dormitory / housing")]),
            BETTER,
        ],
    },
    "orientation": {
        "color": "amber", "icon": "flag",
        "name": "신입생 오리엔테이션", "desc": "입학 오리엔테이션 직후 이해도와 만족도를 확인합니다.",
        "title": "신입생 오리엔테이션 만족도 조사", "mode": "public", "languages": [],
        "questions": [
            _scale("오리엔테이션에 전반적으로 만족한다", "Overall, I am satisfied with the orientation."),
            _scale("수강 신청·학사 제도를 이해하게 되었다", "I now understand course registration and academic rules."),
            _scale("캠퍼스 생활에 필요한 정보를 충분히 얻었다", "I received enough information about campus life."),
            _q("single", "가장 도움이 된 순서는 무엇입니까?", "Which session was most helpful?",
               [("학사 안내", "Academic guidance"), ("캠퍼스 투어", "Campus tour"),
                ("선배와의 대화", "Talk with seniors"), ("생활·안전 안내", "Campus life & safety")]),
            _long("더 알고 싶은 내용이 있으면 적어 주세요", "Is there anything else you want to know? (optional)"),
        ],
    },
    "intl": {
        "color": "sky", "icon": "globe",
        "name": "외국인 유학생 생활·학업", "desc": "유학생의 학업·생활 만족도와 필요한 지원을 다국어로 조사합니다.",
        "title": "외국인 유학생 생활·학업 만족도 조사", "mode": "roster", "languages": ["en"],
        "questions": [
            _scale("전반적으로 우리 대학 생활에 만족한다", "Overall, I am satisfied with my life at this university."),
            _scale("수업 내용을 이해하는 데 어려움이 없다", "I have no difficulty understanding classes."),
            _q("single", "자신의 한국어 실력은 어느 정도입니까?", "How would you rate your Korean?",
               [("초급", "Beginner"), ("중급", "Intermediate"), ("고급", "Advanced")]),
            _q("multi", "가장 필요한 지원을 모두 고르세요", "Select all the support you need.",
               [("한국어 학습", "Korean language learning"), ("학업 상담", "Academic counseling"),
                ("취업·진로", "Career / jobs"), ("주거", "Housing"), ("건강·보험", "Health / insurance"),
                ("비자·체류", "Visa / immigration")]),
            _q("multi", "생활에서 어려운 점을 모두 고르세요", "Select all the difficulties you face.",
               [("언어", "Language"), ("경제적 부담", "Finances"), ("주거", "Housing"),
                ("친구 사귀기", "Making friends"), ("문화 차이", "Cultural differences")], required=False),
            BETTER,
        ],
    },
    "course": {
        "color": "violet", "icon": "book",
        "name": "수업·강의 만족도", "desc": "교과·비교과 수업의 만족도를 익명으로 묻습니다.",
        "title": "수업 만족도 조사", "mode": "roster_anon", "languages": [],
        "questions": [
            _scale("수업 목표와 내용이 분명했다", "The course goals and content were clear."),
            _scale("수업 내용을 잘 이해할 수 있었다", "I could understand the course content well."),
            _scale("질문과 과제에 대한 피드백이 충분했다", "Feedback on questions and assignments was sufficient."),
            _scale("과제와 평가 방법이 적절했다", "Assignments and grading were appropriate."),
            _scale("전반적으로 이 수업에 만족한다", "Overall, I am satisfied with this course."),
            GOOD, BETTER,
        ],
    },
    "needs": {
        "color": "rose", "icon": "chart",
        "name": "프로그램 수요 조사", "desc": "새 프로그램을 열기 전에 관심 분야와 선호 시간을 묻습니다.",
        "title": "학생 프로그램 수요 조사", "mode": "public", "languages": [],
        "questions": [
            _q("multi", "참여하고 싶은 프로그램을 모두 고르세요", "Select all programs you would like to join.",
               [("취업 특강", "Career lectures"), ("어학 강좌", "Language classes"), ("멘토링", "Mentoring"),
                ("문화 체험", "Cultural activities"), ("학습법 워크숍", "Study skills workshop"),
                ("봉사 활동", "Volunteering")]),
            _q("single", "가장 편한 시간대는 언제입니까?", "Which time works best for you?",
               [("평일 오전", "Weekday mornings"), ("평일 오후", "Weekday afternoons"),
                ("평일 저녁", "Weekday evenings"), ("주말", "Weekends")]),
            _q("single", "선호하는 진행 방식은 무엇입니까?", "Which format do you prefer?",
               [("대면", "In person"), ("온라인", "Online"), ("대면·온라인 혼합", "Hybrid")]),
            _long("원하는 프로그램이 있으면 제안해 주세요", "Any program suggestions? (optional)"),
        ],
    },
}

# 문항 편집 화면에서 한 번 눌러 넣는 자주 쓰는 문항
BANK = {
    "overall": ("전반 만족도", _scale("전반적으로 만족한다", "Overall, I am satisfied.")),
    "recommend": ("추천 의향", _scale("다른 학생에게 추천하고 싶다", "I would recommend this to other students.")),
    "again": ("재참여 의향", _scale("다시 참여하고 싶다", "I would participate again.")),
    "useful": ("유익성", _scale("나에게 유익했다", "It was useful to me.")),
    "grade": ("학년", _q("single", "학년을 골라 주세요", "What year are you in?",
                       [("1학년", "1st year"), ("2학년", "2nd year"), ("3학년", "3rd year"),
                        ("4학년 이상", "4th year or above"), ("대학원", "Graduate school")])),
    "channel": ("알게 된 경로", CHANNEL),
    "good": ("좋았던 점", GOOD),
    "better": ("개선할 점", BETTER),
}


# ── 서식 문항에 9개 언어 번역을 채운다 (app/translations.py)
from .translations import KO_TO_EN, complete  # noqa: E402

TITLE_EN = {
    "event": "Program Satisfaction Survey", "campus": "Campus Life Satisfaction Survey",
    "orientation": "Freshman Orientation Satisfaction Survey", "intl": "International Student Life & Study Survey",
    "course": "Course Satisfaction Survey", "needs": "Student Program Needs Survey",
}


def _all_questions():
    for p in PRESETS.values():
        yield from p["questions"]
    for _, q in BANK.values():
        yield q


for _key, _en in TITLE_EN.items():
    KO_TO_EN[PRESETS[_key]["title"]] = _en
for _q_ in _all_questions():
    KO_TO_EN[_q_["text"]["ko"]] = _q_["text"]["en"]
    for _o in _q_["options"]:
        KO_TO_EN[_o["ko"]] = _o["en"]
for _q_ in _all_questions():
    _q_["text"].update(complete(_q_["text"]))
    for _o in _q_["options"]:
        _o.update(complete(_o))
