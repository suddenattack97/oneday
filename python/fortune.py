# -*- coding: utf-8 -*-
"""다축 조합형 한국어 운세 생성기. 날짜 캐시 없음. 항목마다 uuid+시각 시드."""
from __future__ import annotations

import hashlib
import random
import uuid
from collections import deque
from datetime import datetime, timezone
from typing import Any

from calendar_kr import describe_day
from particles import eun_neun, i_ga, eul_reul, euro, gwa_wa, has_batchim, find_particle_bugs

# 옛 이름 유지 (테스트·외부 호출)
_has_batchim = has_batchim


TONES = [
    ("따뜻한", "부드럽게 감싸 안는 말투로"),
    ("단호한", "핵심만 짚어 주는 말투로"),
    ("시적인", "이미지와 운율로"),
    ("유머러스한", "가벼운 농담을 섞어"),
    ("차분한", "낮고 고른 호흡으로"),
    ("격려하는", "등을 두드리듯"),
    ("신비로운", "안개 너머를 보듯"),
    ("현실적인", "발밑의 돌부터 세며"),
    ("장난스러운", "눈을 찡긋하며"),
    ("진지한", "허리를 곧게 세우고"),
    ("다정한", "찻잔을 밀어 주듯"),
    ("대담한", "창문을 활짝 열듯"),
    ("섬세한", "실을 고르듯"),
    ("호탕한", "큰 웃음과 함께"),
    ("담백한", "간을 덜 하고"),
    ("느긋한", "신발끈을 다시 묶듯"),
    ("날카로운", "연필심을 깎듯"),
    ("수줍은", "문틈으로 말하듯"),
    ("명랑한", "창을 두드리듯"),
    ("고요한", "도서관 조명 아래서"),
]

THEMES = [
    "성장", "만남", "정리", "도전", "휴식", "행운", "인내", "변화",
    "집중", "감사", "용기", "균형", "회복", "시작", "마무리", "소통",
    "직관", "성실", "여유", "몰입", "전환", "신뢰", "관찰", "절제",
    "해방", "온기", "호기심", "정직", "유연", "침묵", "리듬", "경계",
    "정돈", "숨고르기",
]

OPENERS = [
    "{date_kr}, {weekday}의 공기가 {mood} 감돕니다.",
    "{headline}다운 하루입니다. {mood} 결이 발끝을 스칩니다.",
    "달력의 {month}월 {day}일을 열자, {theme}의 문이 살짝 열립니다.",
    "{weekday} 아침, {eun_theme} 오늘 유난히 가까이 있습니다.",
    "음력 {lunar_gwa} 겹친 이 날, {tone} 속삭임이 먼저 도착합니다.",
    "{kind_label}의 결이 {weekday} 위에 내려앉아 있습니다.",
    "창밖을 {weather_euro} 읽으면, 오늘의 키워드는 {theme}입니다.",
    "같은 날짜라도 시침이 가리키는 마음은 매번 다릅니다. 오늘은 {theme}.",
    "{date_kr}을 손가락으로 짚자 {i_theme} 먼저 인사합니다.",
    "오늘은 {headline}의 얼굴이지만, 속내는 {theme} 쪽입니다.",
    "{mood} 열린 {weekday}. {eun_theme} 신발장에 앉아 기다립니다.",
    "주머니에서 달력을 꺼낼 필요 없습니다. {date_kr}은 이미 손바닥에 있습니다.",
    "{tone} 하루의 첫 문장은 짧아도 됩니다. 키워드는 {theme}.",
    "문을 열면 {weather} 냄새가 납니다. 오늘의 이름은 {theme}.",
    "{weekday}을 과하게 해석하지 마세요. {eun_theme} 충분합니다.",
    "같은 금요일이어도 오늘의 {eun_theme} 어제와 성이 다릅니다.",
    "시계보다 숨이 먼저입니다. {date_kr}, {mood} 시작하세요.",
    "{kind_label}이라 해서 운세가 정해지진 않습니다. 오늘은 {theme}.",
    "바닥을 쓸듯 {mood} 하루를 엽니다. {eun_theme} 빗자루 끝에 붙어 있습니다.",
]

WEEKDAY_OPENERS = {
    "월요일": [
        "월요일이 문을 엽니다. {eun_theme} 첫 잔보다 먼저 자리에 앉습니다.",
        "알람이 두 번 울린 {weekday}, {mood} 공기가 복도를 채웁니다.",
        "주말의 잔상을 털고, {i_theme} 책상 모서리에 앉습니다.",
        "월요병이라는 말을 오늘만큼은 {theme}으로 바꿔 보세요.",
    ],
    "화요일": [
        "속도가 붙는 {weekday}, {eun_theme} 이메일의 제목줄에 숨어 있습니다.",
        "화요일의 리듬이 {mood} 맞춰집니다. {theme}만 따라가도 됩니다.",
        "아직 한 주의 한가운데는 아닙니다. {eun_theme} 가속 페달입니다.",
    ],
    "수요일": [
        "한 주의 분수령 {weekday}. {eun_theme} 정오를 기점으로 방향을 바꿉니다.",
        "수요일은 양쪽을 다 봅니다. 오늘은 {theme} 쪽 어깨가 내려갑니다.",
        "허들을 넘는 날이 아니라 허들 높이를 재는 {weekday}입니다.",
    ],
    "목요일": [
        "목요일의 약속이 {mood} 겹칩니다. {theme}만 남기고 지워도 됩니다.",
        "금요일의 그림자가 먼저 도착합니다. {eun_theme} 그 그늘에 있습니다.",
        "목요일 저녁 계획보다 오전의 {i_theme} 수지를 맞춥니다.",
    ],
    "금요일": [
        "한 주를 접는 손동작이 {theme} 쪽으로 접힙니다.",
        "주말 예고편을 너무 오래 보지 마세요. {weekday} 자체가 본편입니다.",
        "금요의 공기가 {mood} 낮아집니다. {eun_theme} 그 낮음에 있습니다.",
        "한 주의 마지막 평일, {i_theme} 창가에 기대어 있습니다.",
        "주말을 빌려 오기 전에, {eun_theme} 오늘 안에 있습니다.",
        "금요일이라서 특별할 필요는 없습니다. {eun_theme} 평일의 연장입니다.",
        "이 주의 마지막 햇살이 {theme} 쪽에 머물다 갑니다.",
        "금요 저녁을 과장하지 마세요. {mood} 오늘을 닫으면 됩니다.",
        "창밖이 먼저 주말을 알고 있습니다. 당신은 {theme}만 알면 됩니다.",
        "달력의 금요란은 {theme_eul} 쓰기에 넉넉합니다.",
        "주말을 코앞에 둔 {weekday}, {mood} 공기가 방을 바꿉니다.",
        "책상을 비우기 전에 {theme_eul} 한 칸만 남기세요.",
        "불금의 문턱입니다. {eun_theme} 벌써 옷깃을 여밉니다.",
        "불금이라고 전부 태울 필요는 없습니다. {eun_theme} 작은 불씨면 됩니다.",
        "{date_kr} 금요일. {mood} 열린 문 앞에서 {i_theme} 먼저 퇴근합니다.",
        "페이데이 전이든 후든, 오늘의 단위는 돈이 아니라 {theme}입니다.",
        "금요일 18시는 문이지 결승이 아닙니다. {mood} 통과하세요.",
    ],
    "토요일": [
        "달력 바깥의 {weekday}. {eun_theme} 알람 없이 찾아옵니다.",
        "토요일이 허락한 빈 칸에 {eun_theme} 연필로 적힙니다.",
        "늦잠도 {theme}의 한 형식입니다. 오늘은 그 형식을 존중하세요.",
    ],
    "일요일": [
        "일요일 오후, {eun_theme} 내일을 부드럽게 준비시킵니다.",
        "일요일은 숙제가 아니라 숨입니다. {mood} 들이쉬세요.",
        "내일을 위해 오늘을 희생하지 마세요. {i_theme} 오늘 쪽에 있습니다.",
    ],
}

MOODS = [
    "서늘하고 맑게", "포근하게", "팽팽하게", "느긋하게", "반짝이게",
    "묵직하게", "가볍게", "촉촉하게", "건조하고 선명하게", "따뜻하게",
    "은은하게", "강렬하게", "부드럽게", "또렷하게",
    "선선하게", "눅눅하게", "맑고 짧게", "깊게", "느릿하게", "단정하게",
]

WEATHER_META = [
    "안개", "햇살", "가랑비", "된서리", "산들바람", "노을", "보름달",
    "잔별", "소나기", "박무", "장맛빛", "눈발", "아지랑이", "먹구름",
    "늦더위", "소슬바람", "장마끝", "별빛", "이슬", "해거름",
]

WORK = [
    "일의 실마리는 큰 결단보다 작은 점검에서 풀립니다. 목록을 세 줄만 다시 쓰세요.",
    "회의와 메시지 사이에 공백을 두세요. 그 침묵이 오늘의 생산성입니다.",
    "미뤄 둔 한 가지를 오전에 끝내면 오후가 넓어집니다.",
    "남의 속도에 맞추지 마세요. 당신의 템포가 정확합니다.",
    "협업은 잘 되지만, 책임 소재는 분명히 적어 두세요.",
    "아이디어가 쏟아집니다. 다만 실행은 하나만 고르세요.",
    "거절이 예의인 하루입니다. 범위를 지키는 사람이 일을 살립니다.",
    "문서의 첫 문장을 고치면 전체가 따라옵니다.",
    "실수는 숨기지 말고 빨리 고치세요. 신뢰가 쌓이는 쪽입니다.",
    "새로운 도구를 시험해 볼 타이밍입니다. 다만 백업은 필수.",
    "집중은 짧고 깊게. 25분만 한 문제에 붙어 보세요.",
    "상사나 고객의 말에 숨은 기대를 읽고, 한 줄로 재확인하세요.",
    "성과는 저녁이 아니라 정오 전에 윤곽이 드러납니다.",
    "혼자 하기보다 한 사람에게 초안을 보여주는 편이 빠릅니다.",
    "정리되지 않은 파일 세 개만 치워도 머리가 맑아집니다.",
    "야심 찬 계획보다 ‘끝낼 수 있는 크기’가 행운을 부릅니다.",
    "데이터 한 줄을 의심하세요. 그 의심이 사고를 막습니다.",
    "발표가 있다면 숫자보다 이야기를 앞에 두세요.",
    "루틴을 살짝 바꾸면 막혀 있던 업무가 미끄러지듯 나갑니다.",
    "오늘은 완성보다 방향. 화살표를 고치면 거리는 따라옵니다.",
    "메일은 짧게, 대화는 직접. 오해가 줄어드는 날입니다.",
    "창의력은 산책 십 분에 숨어 있습니다.",
    "팀의 분위기를 살피는 사람이 되세요. 그 시선이 리더십입니다.",
    "마감 직전 수정은 금물. 오전에 잠그고 오후에 다듬으세요.",
    "오늘은 도구를 바꾸지 말고 순서를 바꾸세요. 같은 일이 다르게 풀립니다.",
    "오전에 쓴 초안을 점심 뒤에 다시 보면, 그게 편집입니다.",
    "부탁은 한 번에 하나만. 여러 개를 묶으면 전부 미끄러집니다.",
    "막힌 문장은 소리 내어 읽으세요. 혀가 논리의 구멍을 찾습니다.",
    "할 일 앱을 열기 전에 창밖을 십 초만 보세요. 우선순위가 내려앉습니다.",
    "오늘은 ‘나중에’라는 폴더를 만들지 마세요. 지금 하거나 버린다.",
    "회의 시작 전에 목적 한 줄을 채팅에 올리세요. 시간이 돌아올 겁니다.",
    "막무가내 야근보다 정확한 위임. 오늘은 손을 나누는 날입니다.",
    "파일 이름에 날짜를 넣으세요. 미래의 당신이 고마워합니다.",
    "거창한 전략서 대신 실행 문장 세 개. 그게 오늘의 기획입니다.",
    "오류 메시지를 감정으로 읽지 마세요. 기계는 화난 게 아닙니다.",
    "점심 전에 가장 싫은 일 하나만 처리하면 오후가 선물처럼 남습니다.",
    "동료의 초안을 먼저 칭찬한 뒤 수정하세요. 속도가 붙습니다.",
    "탭을 일곱 개 이상 열어 두지 마세요. 머리가 브라우저를 닮습니다.",
    "오늘은 새 프로젝트를 열지 말고, 열린 것 중 하나를 닫으세요.",
    "손으로 적으면 막힌 업무가 종이 밖으로 나옵니다.",
    "‘대충 전달’이 재작업을 부릅니다. 예시 하나를 붙이세요.",
    "집중이 안 되면 의자를 옮겨 보세요. 장소가 모드를 바꿉니다.",
    "성과 발표는 과장이 아니라 과정. 한 장의 전후 비교면 충분합니다.",
    "이메일 제목을 동사로 시작하세요. 수신자의 하루가 정리됩니다.",
    "오늘은 멀티태스킹을 접고 한 파일만 전체 화면으로.",
    "막힌 협업은 문서가 아니라 삼 분의 통화로 풀립니다.",
    "하루를 접기 전에 내일의 첫 할 일만 적어 두면 월요일이 아니어도 편합니다.",
    "당신의 전문성을 숨기지 마세요. 한 문장으로 선언하는 날입니다.",
]


LOVE = [
    "마음은 이미 기울었습니다. 남은 일은 표현의 온도를 고르는 것뿐.",
    "오늘은 ‘확인’보다 ‘함께 있음’이 관계를 깊게 합니다.",
    "짧은 메시지가 긴 침묵보다 낫습니다. 이모지 하나면 충분할 수도.",
    "오래된 인연이 불쑥 떠오르면, 그 이름을 노트에만 적어두세요. 지금은 관찰의 때.",
    "다툼이 있다면 옳음보다 피곤함을 먼저 인정하세요.",
    "혼자만의 시간을 존중하는 태도가 오히려 매력을 키웁니다.",
    "고백은 저녁 공기보다 산책길에 잘 붙습니다.",
    "상대의 취미에 진심으로 물어보세요. 질문이 선물입니다.",
    "설렘은 계획에서 오지 않습니다. 빈 칸을 남겨 두세요.",
    "가족에게 먼저 따뜻한 한 마디를 건네면 연애 운도 따라 풀립니다.",
    "기대치를 한 단계 낮추면 실망이 사라지고 다정이 남습니다.",
    "오해가 있다면 텍스트 대신 목소리로. 톤이 내용을 구합니다.",
    "새로운 만남은 공동의 일, 배움, 행사 가장자리에 있습니다.",
    "이미 곁에 있는 사람을 다시 보세요. 익숙함 속에 새 면이 있습니다.",
    "오늘은 자존감이 곧 연애운. 먼저 스스로를 편들어 주세요.",
    "가벼운 스킨십보다 긴 눈 맞춤이 유효한 날입니다.",
    "약속 시간을 지키는 것이 가장 로맨틱한 제스처입니다.",
    "과거 이야기에 오래 머물지 마세요. 오늘은 현재 시제.",
    "우정과 사랑의 경계를 서두르지 않아도 됩니다.",
    "작은 선물은 ‘예쁨’보다 ‘나를 기억함’이 핵심입니다.",
    "질투가 스치면 사실 확인 전에 심호흡 세 번.",
    "함께 먹는 음식이 대화보다 먼저 문을 엽니다.",
    "거리를 두는 것도 돌봄입니다. 숨 쉴 틈을 주세요.",
    "마음이 동하면 미루지 마세요. 타이밍이 오늘 쪽에 있습니다.",
    "오늘은 완벽한 문장 대신 서툰 진심. 그게 더 잘 도착합니다.",
    "상대의 침묵을 거절로 번역하지 마세요. 오늘은 바쁨의 철자입니다.",
    "같이 걷는 십 분이 식당의 두 시간보다 가깝습니다.",
    "오래된 대화 창을 열기 전에, 지금 곁에 있는 얼굴을 보세요.",
    "사랑은 사건보다 반복. 오늘도 같은 인사를 조금 더 정확히.",
    "질투가 아니라 결핍입니다. 필요한 말을 직접 주문하세요.",
    "연락이 늦어도 사과는 짧게. 변명보다 다음 약속이 약입니다.",
    "호감은 비밀이 길어질수록 상합니다. 오늘은 조금 새어 나와도 됩니다.",
    "함께 웃은 장면을 한 줄로 남겨 두세요. 그게 내일의 다리입니다.",
    "오늘은 ‘우리’라는 말을 한 번만 더 써 보세요.",
    "과거의 연인을 검색하지 마세요. 알고리즘이 마음을 편집합니다.",
    "손편지가 부담이면 음성 메시지 사십 초. 온도는 충분합니다.",
    "상대의 피곤을 개인 거절로 받지 마세요. 물 한 잔을 권하세요.",
    "설렘을 계획표에 넣지 마세요. 빈 칸이 초대입니다.",
    "다정함의 단위는 거창한 이벤트가 아니라 답장 속도입니다.",
    "오늘은 자랑보다 안부를. 관계가 숨을 쉽니다.",
    "스킨십보다 이름을 정확히 불러 주는 일이 먼저입니다.",
    "이별이 떠오르면 결정을 내리지 마세요. 잠과 밥을 먼저.",
    "호칭을 부드럽게 바꾸면 사이도 따라 바뀝니다.",
    "함께 고른 노래 하나가 긴 대화의 입구입니다.",
    "오늘은 상대의 취향을 외우는 숙제 날이 아니라 물어보는 날.",
    "기대와 요청을 구분하세요. 요청만 전해지면 사랑은 쉬워집니다.",
    "먼저 안아도 됩니다. 타이밍이 문서보다 몸에 있습니다.",
]


MONEY = [
    "충동구매의 유혹이 있습니다. 장바구니에서 하룻밤 재우세요.",
    "작은 고정 지출을 점검하면 의외의 구멍이 보입니다.",
    "오늘은 투자보다 현금 흐름. 들어오는 돈의 길을 닦으세요.",
    "공유와 더치페이를 명확히. 우정이 통장에서 새지 않게.",
    "할인 쿠폰에 속지 마세요. 필요 없는 물건의 할인은 할인이 아닙니다.",
    "부수입의 힌트가 대화 속에 스칩니다. 귀를 열어 두세요.",
    "빚과 약속은 오늘 정리의 대상. 숫자로 직시하세요.",
    "가계부에 이모지를 붙여도 좋습니다. 감정이 소비를 말해 줍니다.",
    "큰돈은 움직이지 말고, 작은 이체를 정확하게.",
    "물건 하나를 팔거나 보내면 공간이 돈이 됩니다.",
    "오늘은 ‘소유’보다 ‘사용’. 이미 있는 것을 꺼내 쓰세요.",
    "계약서의 작은 글씨를 꼭 읽으세요. 행운은 주의와 함께.",
    "커피값 세 번을 모으면 원하는 작은 도구가 됩니다.",
    "금전운은 정오 이후에 맑아집니다. 오전 결제는 보류.",
    "누군가의 보증·대여는 정중히 거절하는 편이 서로에게 이롭습니다.",
    "저축은 금액보다 습관. 오늘 자동이체를 한 칸 올리세요.",
    "가격을 비교하는 십 분이 오후를 풍요롭게 합니다.",
    "선물 예산은 미리 상한을 정하세요. 마음이 카드 한도를 넘지 않게.",
    "집 안의 구독 서비스를 하나 줄이면 숨이 트입니다.",
    "돈 이야기는 수치와 날짜를 적어야 오해가 없습니다.",
    "오늘은 벌기보다 지키기. 자물쇠를 확인하는 날.",
    "뜻밖의 입금이나 환급 소식이 있을 수 있으니 메일함을 보세요.",
    "‘나중에 더 비싸다’는 핑계를 의심하세요.",
    "가치 있는 경험에는 기꺼이, 허영에는 단호히.",
    "오늘은 가격표를 뒤집지 마세요. 필요를 먼저 적으세요.",
    "공돈을 만나면 삼 분의 일은 미래에게 양보하세요.",
    "중고로 돌려보낼 수 있는 물건만 충동에 허락하세요.",
    "카드 명세서를 색깔로 칠해 보세요. 감정이 숫자 옆에 앉습니다.",
    "오늘은 이자보다 관계. 돈 문제로 사람을 재지 마세요.",
    "공동 구매의 단톡방은 오늘은 조용히 관전만.",
    "지갑을 바꾸지 말고 동선을 바꾸세요. 가게 앞을 지나지 않는 길.",
    "세금·공과금을 오전에 처리하면 오후가 홀가분합니다.",
    "‘공짜’ 앞에 시간을 적으세요. 시간이 더 비싼 날입니다.",
    "큰 지출은 하룻밤이 아니라 한 끼를 걸러 결정하세요.",
    "오늘은 투자 영상을 닫으세요. 당신의 현금이 주인공입니다.",
    "빌려준 돈의 기억을 정리하되, 독촉은 내일로.",
    "가계부의 빈 칸은 실패가 아니라 아직 안 산 것입니다.",
    "포인트에 끌려 필요 없는 상품을 집지 마세요.",
    "오늘은 시세 새로고침을 세 번만. 네 번째는 불안입니다.",
    "작은 수선이 새 제품보다 풍요롭습니다. 바늘을 찾으세요.",
    "경조사비는 마음이지 순위가 아닙니다. 상한을 미리 정하세요.",
    "디지털 구독의 결제일을 달력에 표시하세요. 숨은 월세입니다.",
    "흥정은 부끄럽지 않습니다. 오늘은 한 번 물어보는 용기.",
    "비상금 봉투에 이름표를 붙이세요. ‘미래의 나’라고.",
    "오늘은 사고 싶은 목록을 지우는 날. 한 줄이면 충분합니다.",
    "돈의 방향을 말하세요. 모호한 풍요가 새는 구멍입니다.",
    "가격 비교 앱보다 하루의 만족을 재세요. 단위가 다릅니다.",
]


HEALTH = [
    "목과 어깨가 오늘의 약점입니다. 한 시간에 한 번 하늘을 보세요.",
    "물은 커피보다 먼저. 입이 마르기 전에 한 잔.",
    "수면 부채가 있다면 낮잠 20분이 명약입니다.",
    "짠맛과 자극적인 야식을 한 끼만 건너뛰어도 아침이 달라집니다.",
    "걷는 길이 약입니다. 정류장 한 칸 전에 내리세요.",
    "눈의 피로가 감정을 예민하게 만듭니다. 화면 밝기를 낮추세요.",
    "창문을 열어 공기를 바꾸면 머리가 맑아집니다.",
    "오늘은 과한 운동보다 스트레칭. 힘보다 가동 범위.",
    "속이 예민합니다. 따뜻한 음식이 안전합니다.",
    "손을 자주 씻고, 얼굴을 덜 만지세요. 작은 예방이 큰 일을 막습니다.",
    "감정 기복은 혈당과 함께 출렁입니다. 간식을 단백질 쪽으로.",
    "허리를 세우면 말도 세집니다. 자세가 운세입니다.",
    "향 좋은 차를 우리면 호흡이 길어집니다.",
    "이어폰 볼륨을 두 칸 낮추세요. 귀가 마음의 문.",
    "오늘은 약을 임의로 건너뛰지 마세요. 루틴이 보호막입니다.",
    "햇빛을 십 분만 쬐면 기분이 수평을 찾습니다.",
    "무릎과 발목을 따뜻하게. 하체가 약해지는 기류입니다.",
    "깊게 세 번 숨 쉬는 일이 명상보다 먼저입니다.",
    "과음을 부르는 자리가 있어도 두 잔에서 멈추세요.",
    "치아와 잇몸을 점검하기 좋은 타이밍입니다.",
    "손가락 관절을 풀어 주면 생각도 유연해집니다.",
    "차갑게 시작하지 마세요. 몸과 하루를 데운 뒤에 속도를.",
    "허기를 감정으로 착각하지 마세요. 일단 과일 한 조각.",
    "저녁 이후 파란 불빛을 줄이면 내일이 공짜로 좋아집니다.",
    "허리를 접지 말고 무릎을 접으세요. 물건은 내려놓고 집기.",
    "오늘은 찬물 샤워 대신 미지근한 시작. 혈관이 고마워합니다.",
    "손목을 열 바퀴만 돌리세요. 생각이 따라 풀립니다.",
    "코로 들이쉬고 입으로 내쉬면, 감정의 부피가 줄어듭니다.",
    "점심을 걸러 일을 사지 마세요. 뇌는 당이 아니라 리듬입니다.",
    "어깨에 가방을 한쪽으로만 메지 마세요. 오늘의 기울기를 막습니다.",
    "세수를 조금 더 오래. 얼굴이 기분의 스위치입니다.",
    "오늘은 카페인 상한을 두 잔. 세 번째는 대화가 빨라집니다.",
    "발바닥을 바닥에 붙이고 앉으면 말이 차분해집니다.",
    "목이 칼칼하면 말을 아끼세요. 몸이 먼저 쉬는 신호입니다.",
    "스트레칭은 운동 복장이 필요 없습니다. 문틀이 기구입니다.",
    "낮의 졸음은 실패가 아니라 부채. 십 분만 눈을 접으세요.",
    "껌보다 물이 입을 리셋합니다.",
    "오늘은 맵고 짠 것을 한 끼만 건너뛰면 밤이 조용해집니다.",
    "눈 주변을 따뜻하게. 화면이 감정을 말리는 날입니다.",
    "계단을 세 층만 걸어도 기분이 층을 바꿉니다.",
    "허리를 벽에 붙이고 일 분만. 자세가 운세를 교정합니다.",
    "과한 영양제보다 제때 밥. 오늘은 기본이 명약입니다.",
    "코골이가 있다면 옆 사람의 말을 방어로 듣지 마세요. 점검의 때.",
    "손끝을 차갑게 두지 마세요. 온기가 집중을 부릅니다.",
    "오늘은 운동 기록을 자랑하지 말고 호흡 횟수를 세세요.",
    "양치 후에 단것을 이기지 못하면, 잇몸이 오늘의 약점입니다.",
    "무릎을 펴고 일어설 때 한 박자 쉬면 어지럼이 줄어듭니다.",
    "창가의 먼지를 닦으면 폐가 먼저 기뻐합니다.",
]


PEOPLE = [
    "오래된 친구가 생각나면 그 신호를 무시하지 마세요.",
    "처음 보는 사람의 무심한 한 마디가 힌트가 됩니다.",
    "말수가 적은 사람 옆에 앉아 보세요. 정보가 그쪽에 있습니다.",
    "가족 중 연장자의 잔소리가 오늘은 실질적인 조언입니다.",
    "도움을 청하는 쪽이 오히려 관계를 단단하게 합니다.",
    "그룹 채팅의 침묵을 오해하지 마세요. 다들 바쁠 뿐입니다.",
    "어린아이나 후배의 질문에 진지하게 답하면 당신의 하루가 정리됩니다.",
    "반대 의견을 가진 사람을 적으로 두지 마세요. 오늘의 거울입니다.",
    "이름이 잘 기억나지 않는 사람을 다시 만나면, 이번엔 적어두세요.",
    "혼자 해결하고 싶은 마음이 강하지만, 한 사람은 부르세요.",
    "칭찬을 아끼지 마세요. 나간 말이 행운으로 돌아옵니다.",
    "온라인보다 복도, 부엌, 골목에서 인연이 스칩니다.",
    "바쁜 척하는 사람에게는 짧은 음성 메시지가 배려입니다.",
    "오늘의 귀인 색깔은 말이 느린 사람입니다.",
    "다수결보다 한 사람의 전문성을 따르세요.",
    "웃으며 문을 열어 주는 작은 예의가 오후를 바꿉니다.",
    "연락이 뜸했던 선후배에게 ‘밥’ 한 글자면 충분합니다.",
    "타인의 성공 소식에 진심으로 박수. 그 박수가 당신의 몫을 부릅니다.",
    "오가는 말의 온도를 한 단계 높여 보세요. 관계가 녹습니다.",
    "오늘은 소개를 받는 자리라면 꼭 참석하세요.",
    "이름을 두 번 부르면 관계가 선명해집니다.",
    "오늘은 조언 대신 질문을. 상대가 스스로 답을 꺼냅니다.",
    "단톡방의 이모지를 과대해석하지 마세요. 손가락이 바쁠 뿐입니다.",
    "처음 보는 사람 옆에 자리를 남겨 두세요. 공간이 소개입니다.",
    "오래된 오해는 사실 확인 한 줄이면 녹습니다. 오늘은 그 한 줄.",
    "도움을 받은 뒤의 보고가 다음 도움을 부릅니다.",
    "말 빠른 사람 사이에서 천천히 말해도 됩니다. 그게 오늘의 매력.",
    "결을 달리하는 사람을 교정하지 마세요. 번역하면 됩니다.",
    "오늘은 선배를 ‘선생님’처럼, 후배를 ‘동료’처럼.",
    "침묵하는 사람에게 숙제를 던지지 마세요. 같이 기다리는 쪽이 예우.",
    "모임이 부담이면 도착 시간과 떠날 시간을 미리 적어 두세요.",
    "칭찬은 공개, 조언은 귓속말. 오늘의 매너입니다.",
    "남의 집 이야기를 당신의 거울로 쓰지 마세요.",
    "먼저 자리를 비워 주는 사람이 오늘의 귀인입니다.",
    "연락처를 받고 당일 한 줄. 미루면 인연이 식습니다.",
    "논쟁에서 이기려 하지 마세요. 남는 것은 관계의 온도입니다.",
    "아이의 농담을 웃어 주면 어른의 하루가 풀립니다.",
    "오늘은 소개팅이 아니어도 소개를 해 주세요. 다리가 되는 날.",
    "거절은 완전한 문장으로. ‘나중에’는 상대를 매달아 둡니다.",
    "같은 말을 세 번 반복하는 사람을 끊어 주지 마세요. 오늘은 듣는 쪽의 운입니다.",
    "복도에서 나눈 삼십 초가 회의보다 진실일 수 있습니다.",
    "오늘은 무리의 가장자리에 서 보세요. 시야가 넓어집니다.",
    "감사 인사는 짧고 구체적으로. ‘그때 그 파일’처럼.",
]


CAUTIONS = [
    "서두르다 놓치는 열쇠·카드·파일을 두 번 확인하세요.",
    "말의 끝이 날카로워지기 쉬운 날. 보내기 전에 한 호흡.",
    "젖은 길과 계단을 경계하세요. 몸의 균형이 잠깐 흐트러집니다.",
    "남의 비밀을 화제로 삼지 마세요. 메아리가 밤 사이에 돌아옵니다.",
    "동시에 세 가지를 하지 마세요. 하나는 반드시 떨어집니다.",
    "약속 장소를 착각하기 쉽습니다. 지도를 미리 열어 두세요.",
    "자존심 싸움을 피하세요. 이기는 쪽이 없습니다.",
    "화면 속 링크를 급하게 누르지 마세요. 오늘은 신중.",
    "과한 자신감이 실수를 부릅니다. 체크리스트를 친구로.",
    "밤늦은 논쟁은 패배입니다. 내일의 당신에게 맡기세요.",
    "날씨·옷차림을 얕보지 마세요. 겉옷을 하나 더.",
    "‘대충’이 가장 비싼 선택이 되는 날입니다.",
    "닫히는 문에 손과 마음을 넣지 마세요.",
    "비교의 함정. 남의 하이라이트는 당신의 하루가 아닙니다.",
    "서명이 필요한 서류는 내일로 미뤄도 늦지 않다면 미루세요.",
    "소음을 무시하지 마세요. 기계든 마음이든 정비가 필요.",
    "빈정거림을 유머로 착각하지 마세요. 상대는 기억합니다.",
    "길을 건너기 전 한 번 더. 오늘의 주의는 발끝에.",
    "감정의 전송 버튼을 잠그세요. 초고는 메모장에.",
    "배고플 때 중요한 결정을 내리지 마세요.",
    "빌려준 물건의 행방을 오늘은 추적하지 마세요. 관계만 상합니다.",
    "과한 카페인은 불안을 가장합니다.",
    "‘마지막 한 잔, 마지막 한 판’을 거절하는 연습.",
    "창가의 물건이 떨어지기 쉽습니다. 가장자리를 치우세요.",
    "비밀번호를 소리 내어 입력하지 마세요. 오늘은 벽도 듣습니다.",
    "급하게 보낸 위치는 한 번 더 확인. 골목이 비슷한 날입니다.",
    "자정이 넘는 쇼핑을 잠으로 바꾸세요. 클릭이 후회를 예약합니다.",
    "화가 목까지 차면 전송 대신 메모장. 초고는 증거가 아닙니다.",
    "젖은 손으로 플러그를 만지지 마세요. 오늘의 주의는 물과 전기.",
    "길을 걸으며 화면을 보지 마세요. 발끝이 운세의 약점입니다.",
    "약속 시간을 ‘대략’으로 두지 마세요. 오해가 교통체증입니다.",
    "남의 실수를 단톡에 올리지 마세요. 스크린샷이 밤을 넘깁니다.",
    "열린 창 근처의 서류를 집게로. 바람이 기밀을 좋아합니다.",
    "과한 자신감의 이메일은 초안함에 하룻밤.",
    "오늘은 새 앱 권한을 전부 허용하지 마세요.",
    "술자리의 ‘한 잔만 더’는 내일의 일정과 바꾸지 마세요.",
    "뛰어가면 실수가 따라옵니다. 오늘은 엘리베이터를 기다리세요.",
    "감정으로 쓴 평가를 공개 채널에 올리지 마세요.",
    "가방 지퍼를 두 번. 오늘의 분실운이 살짝 열려 있습니다.",
    "비 예보를 무시하지 마세요. 하늘이 농담하는 날이 아닙니다.",
    "동시에 두 사람과 깊게 이야기하려 하지 마세요. 둘 다 옅어집니다.",
    "서명란의 날짜를 자동완성하지 마세요. 오늘은 손으로.",
    "화가 난 운전은 한 정거장 전에 내리세요.",
    "‘다들 그렇게 해’를 방패로 쓰지 마세요. 책임이 남습니다.",
    "노트북을 차 안에 두지 마세요. 열과 눈길이 함께 옵니다.",
    "늦은 밤의 확신은 아침까지 보류. 어둠이 확대를 합니다.",
    "빌린 말투로 화내지 마세요. 목소리는 당신의 얼굴입니다.",
]


ITEMS = [
    "손수건", "따뜻한 머그잔", "연필", "작은 노트", "북클립", "손크림",
    "우산", "흰 양말", "은색 열쇠고리", "향 좋은 비누", "엽서", "책갈피",
    "텀블러", "머리끈", "동전 몇 닢", "손거울", "스티커", "실반지",
    "손난로", "이어폰", "손편지", "접힌 지도", "나뭇잎 책갈피", "빨간 도장",
    "세모난 클립", "파란 볼펜", "손부채", "작은 돌", "리본", "손전등",
    "바늘과 실", "티백", "소금 한 꼬집", "손시계", "흰 손수건", "노란 메모지",
    "선글라스", "접이식 부채", "모기향", "얼음컵", "짧은 빗", "명함 한 장",
    "집게핀", "손선풍기", "작은 종", "유리구슬", "우표", "접힌 손수건",
]

COLORS = [
    ("먹색", "#1C1917"), ("한지색", "#F4EFE6"), ("단청홍", "#C0392B"),
    ("청화색", "#1E4D8C"), ("쑥색", "#5B7040"), ("치자노랑", "#E2B33C"),
    ("자두색", "#6B2D5B"), ("바다남", "#1B6B7A"), ("복숭아", "#F3C1B0"),
    ("먹감", "#3F3A36"), ("은빛", "#C5C8CE"), ("먹녹", "#2F4F4F"),
    ("연분홍", "#F2C9D1"), ("밤색", "#6B3A2A"), ("하늘", "#A9D2E4"),
    ("금빛", "#C9A227"),
]

TIMES = [
    "새벽 다섯 시 무렵", "출근길", "오전 열 시", "점심 직후",
    "오후 세 시", "노을 질 때", "저녁 여덟 시", "밤 열 시 넘어서",
    "비 그친 직후", "첫 차를 놓친 다음", "커피가 식을 무렵", "달 뜰 때",
    "퇴근 벨이 울릴 때", "창문을 연 직후", "주말이 열리기 직전", "알람이 두 번째 울릴 때",
]

LUCKY_NUMS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 16, 21, 24, 28, 33, 42, 48, 108]
LUCKY_SHAPES = ["dots", "verb", "amulet", "pocket", "recipe", "map"]

DIRECTIONS = ["동쪽", "서쪽", "남쪽", "북쪽", "창가 쪽", "물 흐르는 쪽", "언덕 위", "골목 안쪽"]

FOODS = [
    "따뜻한 국물", "김이 오르는 밥", "제철 과일", "고소한 견과",
    "부드러운 떡", "담백한 생선", "된장의 구수함", "달지 않은 차",
    "구운 김", "계란찜", "미역국", "콩국", "군고구마", "식혜",
    "냉이국", "열무김치", "약과 한 조각", "호두과자", "숭늉", "바나나",
]

POEMS = [
    "창에 앉은 먼지도 오늘의 금입니다.",
    "서두르지 않는 발이 먼저 도착합니다.",
    "말보다 물이, 물보다 숨이 깊습니다.",
    "접힌 종이 안에서 길이 다시 펴집니다.",
    "그림자는 당신이 빛 쪽에 있다는 증거.",
    "작은 문이 큰 집보다 따뜻할 때가 있습니다.",
    "이름을 부르면 관계가 숨을 쉽니다.",
    "오늘은 완벽한 문장 대신 정직한 마침표.",
    "빈 잔이 있어야 차가 들어갑니다.",
    "넘어질 듯한 다리가 산을 기억합니다.",
    "달빛은 빌린 것이어도 밤은 진짜입니다.",
    "한 줌의 소금이 국을 살립니다.",
    "닫힌 책갈피 사이에 여름이 남아 있습니다.",
    "당신의 하루는 남의 하이라이트가 아닙니다.",
    "칼날보다 도마가 요리를 완성합니다.",
    "천천히 걷는 사람이 풍경을 가집니다.",
    "실수 위에 새 종이를 겹치면 편지가 됩니다.",
    "비 온 뒤의 흙냄새가 용기의 향입니다.",
    "창을 열면 방이 세계를 닮습니다.",
    "기다림도 일의 한 형식입니다.",
    "단추를 채우듯 마음을 하나씩.",
    "낮은 의자가 긴 대화를 만듭니다.",
    "불씨를 꺼트리지 않으면 새벽은 옵니다.",
    "오늘의 당신은 어제의 숙제가 아닙니다.",
    "잎이 떨어지는 방향이 바람의 이름입니다.",
    "작은 정직이 큰 운을 부릅니다.",
    "주머니 속 동전이 길을 밝힐 수도.",
    "침묵을 적대하지 마세요. 말이 쉬고 있습니다.",
    "흙을 만지면 계획이 현실의 무게를 얻습니다.",
    "한 줄의 편지가 알고리즘보다 강합니다.",
    "빗금 친 어제 위로 새 날짜가 올라옵니다.",
    "팔꿈치를 테이블에 올려도 되는 밤입니다.",
    "별은 멀리 있어도 마음은 닿습니다.",
    "접시가 비어야 다음 음식이 옵니다.",
    "웃음이 먼저 도착하고 이유가 따라옵니다.",
    "실타래의 끝은 언제나 가까운 곳에.",
    "오늘의 한 걸음이 내일의 지도입니다.",
    "종이 위의 연필자국은 지워져도 방향은 남습니다.",
    "온기가 있는 쪽으로 의자를 돌리세요.",
    "파도가 물러간 자리가 오늘의 길입니다.",
    "접힌 우산도 오늘의 하늘입니다.",
    "숟가락이 먼저 도착하고 배가 따라옵니다.",
    "단추 하나가 옷을 완성하듯, 한 문장이 하루를 붙듭니다.",
    "먼 길의 이정표는 가까운 돌입니다.",
    "종이컵의 온기가 손보다 정직합니다.",
    "비 온 뒤의 지렁이가 용기의 속도를 압니다.",
    "닫힌 엘리베이터 문이 다음 층을 약속합니다.",
    "연필 깎은 냄새가 시작의 향입니다.",
    "낮은 담장이 긴 이웃을 만듭니다.",
    "오늘 신은 신발이 내일의 지도를 닮습니다.",
    "접시 위의 빈 자리가 다음 맛을 초대합니다.",
    "창틀의 먼지가 계절의 서명입니다.",
    "한 잔의 물이 긴 연설을 이깁니다.",
    "주머니의 손수건이 마음의 예비타이어입니다.",
    "밤의 가로등이 낮의 약속을 지켜 줍니다.",
    "떨어진 잎이 나무의 실패는 아닙니다.",
    "열쇠구멍은 작아도 집이 열립니다.",
    "천천히 끓인 국이 급한 불을 이깁니다.",
    "당신의 그림자가 동행을 거절한 적이 없습니다.",
    "빗금은 지움이 아니라 다시 쓰기입니다.",
    "작은 종소리가 큰 문을 엽니다.",
    "오늘은 완벽한 원 대신 정직한 타원.",
    "남은 실이 옷보다 긴 이야기를 합니다.",
]


CLOSERS = [
    "이 글은 한 번만 유효합니다. 같은 날짜라도 다음 장은 다릅니다.",
    "운세는 지도이지 족쇄가 아닙니다. 발은 당신의 것.",
    "지금 창을 한 번 만져 보세요. 하루가 실재가 됩니다.",
    "좋은 하루를, 그리고 조금 이상한 하루를.",
    "다 믿지 않아도 됩니다. 한 문장만 주머니에 넣으세요.",
    "별을 빌려 썼습니다. 반환 기한은 오늘의 끝.",
    "이 예언은 친절하려고 애쓴 결과입니다.",
    "닫는 종소리 전에, 물 한 모금.",
    "행운은 이미 출발했습니다. 당신이 문 앞에 서 있는지가 문제.",
    "다시 섞어도 다른 패가 나옵니다. 그게 이 앱의 약속입니다.",
    "오늘의 문장을 누군가에게 읽어 주지 않아도 됩니다. 당신 것만으로 충분.",
    "해가 기울면 이 글도 부드럽게 만료됩니다.",
    "접어 둔 문장이 밤에 다시 펴져도 괜찮습니다.",
    "이 글의 유효기간은 잠들기 전입니다.",
    "운세를 캡처하지 마세요. 발에 붙여 두세요.",
    "오늘의 끝은 실패가 아니라 페이지 넘김입니다.",
    "같은 날짜의 다음 판은 다른 별자리를 빌립니다.",
    "믿은 문장만 남고 나머지는 종이로 돌아가면 됩니다.",
    "창을 닫아도 오늘이 바깥에 남지는 않습니다.",
    "이 예언은 숙제가 아닙니다. 초대장입니다.",
    "주머니의 문장이 무거우면 하나만 남기세요.",
    "별은 빌려 갔으니, 발은 돌려 주지 않아도 됩니다.",
    "다 읽지 못한 채로 잠들어도 운세는 화내지 않습니다.",
    "내일의 당신이 오늘의 각주를 달 겁니다.",
    "이 앱은 점을 치는 게 아니라 문장을 섞을 뿐입니다.",
    "마지막 줄은 언제나 당신의 몫입니다.",
]


TITLES = [
    "{theme}의 {weekday}",
    "{tone} {month}월",
    "오늘의 열쇠는 {item}",
    "{color} 쪽을 보는 날",
    "시침이 {theme_eul} 가리킴",
    "{kind} 위에 놓인 {theme}",
    "작은 {item}, 큰 {theme}",
    "{weekday}에 놓는 {item}",
    "{tone} 하루의 {theme}",
    "{month}월의 {item}",
    "숫자 {lucky_no}번의 {weekday}",
    "{color} 주머니",
    "{theme}만 남긴 {weekday}",
    "오늘은 {food} 쪽으로",
    "{direction}에서 온 {theme}",
    "{time}의 {theme}",
    "{item_i} 먼저인 날",
    "{theme} 한 줌",
    "주머니 속 {item}",
    "{color} 창을 열어",
    "{food} 한 접시의 {theme}",
    "{tone} 숨의 {theme}",
    "{lucky_no}번 방의 {theme}",
    "{theme}만 남긴 오후",
    "{weekday_eul} 작게 읽고",
    "{month}월 {day}일의 {item}",
    "{direction} 골목의 {theme}",
    "{tone} {item}",
    "오늘은 {theme} 외엔 조용히",
    "{color} {item}",
    "시침이 {lucky_no}에 멈춤",
    "{food_gwa} {theme}",
    "{item_eul} 챙기는 {weekday}",
    "{theme_eun} 오늘의 제목",
    "{item} 옆의 {theme}",
    "창가의 {theme}",
    "{tone} {food}",
    "{kind}의 오후",
    "{theme_eul} 주머니에",
    "짧은 {theme}",
    "{month}월 {day}일, {tone}",
    "{color} 잉크",
    "{food} 전의 {theme}",
    "오늘은 {item}만",
    "{theme} 쪽으로",
    "{lucky_no}걸음 뒤",
    "{direction} 창의 {theme}",
    "{time}의 {item}",
    "{headline_eul} 작게",
    "{color} {theme}",
    "한 줌의 {theme}",
    "{weekday} {lucky_no}번",
    "{item_i} 먼저",
    "{theme_eun} 창가에",
    "{tone} {direction}",
    "{kind} 위의 {item}",
]


LAYOUTS = ["classic", "letter", "magazine", "whisper", "bulletin", "scroll", "recipe", "field-notes"]

WEEKDAY_FLAVOR = {
    "월요일": [
        "시작의 문턱에서", "알람이 남긴 여운 속에서", "첫 잔의 김이 오를 때",
        "주말을 주머니에 접어 넣고", "복도 불이 켜지기 전에", "빈 메일함 앞에서",
        "신발끈을 다시 묶으며", "월요라는 단어를 작게 읽고",
    ],
    "화요일": [
        "속도가 붙는 오후를 향해", "제목줄이 많아지기 전에", "가속의 첫 기어에서",
        "화요의 템포에 맞춰", "아직 한가운데가 아닌 자리에서", "이메일의 여백을 남기고",
        "리듬이 자리를 잡을 때", "속도를 자랑하지 않고",
    ],
    "수요일": [
        "한 주의 분수령에서", "정오를 기준으로 접히며", "허들 높이를 재며",
        "양쪽 어깨를 내려놓고", "수요일의 거울 앞에서", "절반을 축하하듯",
        "방향을 한 번만 고치고", "남은 사흘을 과대포장하지 않고",
    ],
    "목요일": [
        "약속과 실무가 겹치는 결에서", "금요일의 그림자가 닿기 전에",
        "목요의 예고편을 너무 오래 보지 않고", "겹친 일정을 한 겹 벗겨",
        "거의-주말의 조급함을 내려놓고", "오전의 실무를 먼저 닫으며",
        "약속의 온도를 한 단계 낮추고", "목요일이라는 이음새를 조이며",
    ],
    "금요일": [
        "마침표를 찍기 직전", "주말의 문턱을 넘기기 전에",
        "옷깃을 금요일 쪽으로 돌리며", "책상 위의 할 일을 접으며",
        "한 주의 마지막 페이지에서", "주말을 빌려 오기 직전에",
        "작은 불씨만 남기고", "금요 햇살이 책상 끝에 닿을 때",
        "한 주를 접어 주머니에 넣고", "마지막 평일의 호흡으로",
        "창가의 금요 그림자를 밟으며", "주말 예고를 꺼 두고",
        "금요일을 평일처럼 대하며", "한 주의 먼지를 털지 않은 채로",
        "금요란의 빈 칸을 쓰다듬으며", "오후의 속도가 느려질 때",
        "이 주의 마지막 커피잔을 비우며",
        "퇴근 벨이 울리기 직전", "불금의 네온이 켜지기 전에",
        "18시를 결승이 아니라 문으로 보며",
    ],
    "토요일": [
        "달력 바깥의 시간을 열어", "알람 없는 공기 속에서", "브런치 전의 여백에서",
        "할 일 목록을 접은 채로", "늦잠을 형식으로서 존중하며",
        "도시가 느려진 골목에서", "약속을 느슨하게 묶고", "쉬는 일을 일처럼 대하지 않고",
    ],
    "일요일": [
        "내일을 부드럽게 준비하며", "숙제 대신 숨을 고르며", "오후 햇살을 길게 늘이고",
        "내일을 위해 오늘을 희생하지 않고", "가방을 미리 싸되 마음은 남겨 두고",
        "주말을 과장해서 닫지 않고", "일요일의 정적 속에서", "리셋이 아니라 이어 쓰며",
    ],
}

MONTH_FLAVOR = {
    1: ["하얗게 비운 종이 위에서", "새해의 여백을 앞에 두고", "아직 잉크가 마르기 전에",
        "첫 페이지를 펼친 채로", "찬 햇살이 책상 끝에 닿을 때", "빈 달력을 쓰다듬으며",
        "서리가 창문 무늬를 그릴 때", "목도리 끝을 만지작거리며"],
    2: ["아직 추운 바람 사이에서", "잔설이 그늘에 남은 골목에서", "해동의 기척을 기다리며",
        "입춘 언저리의 공기를 마시며", "외투를 완전히 벗지 못한 채로", "짧은 낮을 아껴 쓰며",
        "창가의 물이 덜 언 자리에서", "봄을 예고만 하고"],
    3: ["흙이 숨 쉬는 냄새와 함께", "바람이 먼지를 올릴 때", "개나리보다 흙이 먼저인 자리에서",
        "봄비 전의 건조함 속에서", "창문을 처음 길게 열고", "씨앗을 고르듯",
        "옷깃과 햇살 사이에서", "겨우내 접힌 마음을 펴며"],
    4: ["꽃보다 잎이 먼저인 자리에서", "꽃가루가 글씨를 흐리기 전에", "봄비가 구두를 적실 때",
        "연초록이 난간에 앉을 때", "외투를 팔에 걸친 채로", "낮이 갑자기 길어져",
        "창을 열고도 춥지 않은 저녁에", "잎맥을 세듯"],
    5: ["초록이 번지는 창가에서", "낮이 일을 밀어붙이기 전에", "단오의 쑥 냄새가 스칠 때",
        "그늘이 아직 귀한 거리에서", "창문을 끝까지 열고", "어린 잎이 손을 흔들 때",
        "초여름이 문턱에 앉기 전에", "바람이 얇아진 옷 사이로"],
    6: ["장마 앞 습한 빛 속에서", "공기가 무거워지기 전에", "초여름의 그늘을 찾아",
        "선풍기를 아직 낮춰 두고", "비가 오기 전의 냄새와 함께", "낮이 길어 지친 눈으로",
        "얼음이 필요해지기 직전에", "습기를 핑계 삼지 않고"],
    7: ["그늘을 찾아 걷는 보폭으로", "한낮을 피해 말을 고르며", "얼음이 녹기 전에",
        "선풍기 칸을 하나 낮추고", "매미가 목을 고를 때", "그늘과 그늘 사이를 잇고",
        "땀을 감정의 증거로 쓰지 않고", "긴 낮을 쪼개 쓰며"],
    8: ["더위의 끝자락을 손에 쥐고", "처서가 지나간 공기에 기대어",
        "매미 소리가 한 톤 낮아진 저녁에", "얼음컵의 물기를 닦으며",
        "늦여름 그림자가 길어질 때", "선풍기 바람을 한 칸 줄이고",
        "해가 조금 일찍 기울 무렵", "땀이 아니라 먼지가 먼저인 골목에서",
        "여름을 과장해서 보내지 않고", "노을이 두꺼워진 창가에서"],
    9: ["곡식과 달이 익어 가는 밤에", "선선함이 소매에 앉을 때", "보름이 가까워진 공기 속에서",
        "여름 옷을 아직 접지 못한 채로", "창문을 밤에 닫으며", "결실을 재촉하지 않고",
        "첫 긴소매를 가방에 넣고", "귀뚜라미가 시계를 대신할 때"],
    10: ["하늘이 높아진 골목에서", "마른 바람이 글씨를 말릴 때", "낙엽이 구두를 덮기 전에",
        "한글의 획처럼 짧게 말하고", "외투의 첫 단추를 끼우며", "낮과 밤의 온도 차를 존중하고",
        "감이 빨개진 담장 아래에서", "하늘만 올려다봐도 되는 오후에"],
    11: ["외투 깃을 세우며", "초저녁이 빨리 내려앉을 때", "감과 바람 사이에서",
        "난방을 켜기 전의 실내에서", "목도리를 아직 여미지 않고", "짧은 낮을 아껴 걸으며",
        "낙엽이 끝난 골목에서", "손끝이 먼저 계절을 알릴 때"],
    12: ["불빛과 김이 오르는 실내에서", "긴 밤을 친구로 삼고", "창에 김이 서는 아침에",
        "실내의 온기를 과신하지 않고", "거리를 짧게 잇고", "불을 먼저 켜고 말을 고르며",
        "한 해의 마지막 페이지에서", "손난로보다 손을 맞잡으며"],
}

MONTH_OPENERS = {
    8: [
        "늦여름 {month}월, {eun_theme} 그늘 쪽에 앉아 있습니다.",
        "처서가 지난 {date_kr}, {mood} 바람이 소매를 스칩니다.",
        "매미가 한 박자 쉬는 {weekday}, 오늘의 이름은 {theme}입니다.",
        "얼음이 빨리 녹는 오후, {i_theme} 그늘을 권합니다.",
    ],
    7: [
        "한여름의 {weekday}, {eun_theme} 그늘에서 먼저 인사합니다.",
        "긴 낮을 쪼개 쓰는 {date_kr}, 키워드는 {theme}.",
    ],
    1: [
        "흰 종이 같은 {month}월, {eun_theme} 첫 문장에 앉습니다.",
    ],
    12: [
        "긴 밤의 {weekday}, {eun_theme} 실내 조명 아래에 있습니다.",
    ],
}

ASIDES = [
    "오늘은 증명보다 연습이 이깁니다.",
    "작은 의식이 큰 계획을 이끕니다.",
    "이름을 붙여야 마음이 물건을 기억합니다.",
    "서두르지 않는 사람이 줄을 이깁니다.",
    "빈 칸을 두려워하지 마세요. 오늘은 여백의 날.",
    "완벽한 준비보다 출발의 자세.",
    "소리가 커진다고 뜻이 깊어지지는 않습니다.",
    "한 번의 고개가 열 줄의 채팅을 이깁니다.",
    "오늘은 기록을 자랑하지 말고 호흡을 기록하세요.",
    "접어 둔 마음이 펴질 때는 억지로 다리지 마세요.",
    "지도에 없는 골목이 오늘의 지름길일 수 있습니다.",
    "같은 말을 부드럽게 반복하는 일이 설득입니다.",
    "창을 닫아도 계절은 문틈으로 옵니다.",
    "오늘은 비교 탭을 닫으세요. 단위가 다른 삶입니다.",
    "손이 먼저 움직이면 생각이 따라옵니다.",
    "작은 정리가 큰 운을 초대합니다.",
    "오늘은 구호보다 물 한 잔.",
    "실패를 이야기해도 되는 저녁입니다.",
    "한 사람을 진심으로 도우면 하루가 정리됩니다.",
    "서두른 결론을 내일의 각주로 남겨 두세요.",
]

HOLIDAY_LINES = [
    "{names}의 결이 운세 위에 겹쳐 있습니다. 이날의 뜻을 한 번만 떠올려 보세요.",
    "달력이 {eul_first} 가리키니, {eun_theme} 그저 추상명사가 아닙니다.",
    "{names} — 이 이름이 오늘의 배경음악입니다.",
    "{first} 위에서 {eun_theme} 구호가 아니라 실무가 됩니다.",
    "오늘은 {first}의 뜻을 한 숟갈만 곁들이면 충분합니다.",
    "{names}이라서 거창할 필요는 없습니다. {theme} 한 줌이면 됩니다.",
    "기념일의 옷을 입히지 않아도, {eun_first} 이미 공기입니다.",
    "{eul_first} 과잉 해석하지 마세요. {mood} 지나가는 편이 낫습니다.",
]


def _seed_rng(extra: str = "") -> tuple[random.Random, str, str]:
    uid = uuid.uuid4().hex
    ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    raw = f"{uid}:{ts}:{extra}"
    digest = hashlib.sha256(raw.encode()).hexdigest()
    rng = random.Random(int(digest[:16], 16))
    return rng, uid, raw


_RECENT_SENTENCES: deque[str] = deque(maxlen=140)


def _pick(rng: random.Random, seq, used: set | None = None, remember: bool = False):
    if used is None:
        used = set()
    blocked = set(used)
    if remember:
        blocked |= set(_RECENT_SENTENCES)
    choices = [x for x in seq if x not in blocked]
    if not choices:
        choices = [x for x in seq if x not in used]
    if not choices:
        choices = list(seq)
    item = rng.choice(choices)
    used.add(item)
    if remember and isinstance(item, str):
        _RECENT_SENTENCES.append(item)
    return item


def _fmt_opener(template: str, ctx: dict[str, Any]) -> str:
    return template.format(**ctx)


def _lucky_texts(rng, item, color_name, lucky_no, time_of, direction, food, used):
    shape = _pick(rng, LUCKY_SHAPES, used.setdefault("lucky_shape", set()))
    if shape == "dots":
        lucky_line = (
            f"행운의 물건 {item} · 색 {color_name} · 숫자 {lucky_no} · "
            f"시간대 {time_of} · 방향 {direction} · 음식 {food}."
        )
        lucky_bridge = (
            f"행운의 물건은 {item}, 색은 {color_name}, 숫자는 {lucky_no}. "
            f"억지로 맞추지 말고 눈에 띄면 집어 드세요."
        )
    elif shape == "verb":
        lucky_line = (
            f"오늘은 {eul_reul(item)} 챙기세요. 색은 {color_name}, 숫자는 {lucky_no}, "
            f"{time_of}, {direction}, 음식은 {food}."
        )
        lucky_bridge = (
            f"{time_of} {euro(direction)} 지나다 {eul_reul(item)} 보면, "
            f"그게 오늘 숫자 {lucky_no}번의 뜻입니다."
        )
    elif shape == "amulet":
        lucky_line = (
            f"부적: {item} / {color_name} / {lucky_no} / {time_of} / {direction} / {food}"
        )
        lucky_bridge = (
            f"{item} 하나, {color_name} 한 점, 숫자 {lucky_no}번 — 이 셋이 오늘의 부적입니다."
        )
    elif shape == "pocket":
        lucky_line = (
            f"{eul_reul(item)} 주머니에, {eul_reul(color_name)} 옷깃에. "
            f"{lucky_no} · {time_of} · {direction} · {food}."
        )
        lucky_bridge = (
            f"주머니에 {item}, 눈앞에 {color_name}. "
            f"숫자 {lucky_no}번은 외우지 말고 스치기만 해도 됩니다."
        )
    elif shape == "recipe":
        lucky_line = (
            f"오늘의 레시피: {item} 한 줌, {color_name} 한 방울, "
            f"{food}, {time_of}, {direction}. 숫자 {lucky_no}번은 간입니다."
        )
        lucky_bridge = (
            f"{eul_reul(food)} 고를 때 {eul_reul(item)} 떠올리면, "
            f"숫자 {lucky_no}번이 간을 맞춥니다."
        )
    else:
        lucky_line = (
            f"지도: {direction} → {time_of} → {item}. "
            f"색 {color_name}, 숫자 {lucky_no}, 식사는 {food}."
        )
        lucky_bridge = (
            f"{euro(direction)} 발걸음을 돌리다 {eul_reul(item)} 보면 "
            f"그게 오늘의 지도입니다."
        )
    return lucky_line, lucky_bridge



def _join_paras(*parts: str) -> str:
    return "\n\n".join(x.strip() for x in parts if x and str(x).strip())


FRIDAY_HOT = ("불금", "퇴근", "18시", "페이데이")
_WEEKDAY_NAMES = ("월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일")


def _hot_in(text: str) -> set[str]:
    return {t for t in FRIDAY_HOT if t in (text or "")}


def _without_hot(seq, hot_used: set):
    seq = list(seq)
    if not hot_used:
        return seq
    filtered = [x for x in seq if not (isinstance(x, str) and _hot_in(x))]
    return filtered or seq


def _is_dull_title(title: str, weekday: str, headline: str) -> bool:
    t = (title or "").strip()
    banned = {
        f"{weekday} 기운",
        f"{headline} 기운",
        f"{weekday}의 기운",
        f"{headline}의 기운",
    }
    if t in banned:
        return True
    if "기운" in t or "아니라" in t:
        return True
    for wd in _WEEKDAY_NAMES:
        if t == f"{wd} 기운" or t == f"{wd}의 기운":
            return True
    return False


def _note_friday_hot(used: dict, *texts: str) -> None:
    bag = used.setdefault("friday_hot", set())
    for text in texts:
        bag.update(_hot_in(text or ""))


def compose_fortune(day_info: dict[str, Any], used: dict[str, set] | None = None) -> dict[str, Any]:
    rng, uid, seed_raw = _seed_rng(day_info.get("date", ""))
    if used is None:
        used = {}

    weekday = day_info["weekday"]
    headline = day_info["headline"]
    kind_label = day_info["kind_label"]
    lunar = day_info["lunar"]["label"].replace("음력 ", "")
    month = day_info["month"]
    day = day_info["day"]
    date_kr = f"{day_info['year']}년 {month}월 {day}일"
    hot_used = used.get("friday_hot", set()) if weekday == "금요일" else set()

    tone_pair = _pick(rng, TONES, used.setdefault("tone", set()))
    tone, tone_adv = tone_pair
    theme = _pick(rng, THEMES, used.setdefault("theme", set()))
    mood = _pick(rng, MOODS, used.setdefault("mood", set()))
    weather = _pick(rng, WEATHER_META, used.setdefault("weather", set()))
    work = _pick(rng, WORK, used.setdefault("work", set()), remember=True)
    love = _pick(rng, LOVE, used.setdefault("love", set()), remember=True)
    money = _pick(rng, MONEY, used.setdefault("money", set()), remember=True)
    health = _pick(rng, HEALTH, used.setdefault("health", set()), remember=True)
    people = _pick(rng, PEOPLE, used.setdefault("people", set()), remember=True)
    caution = _pick(rng, CAUTIONS, used.setdefault("caution", set()), remember=True)
    item = _pick(rng, ITEMS, used.setdefault("item", set()))
    color_name, color_hex = _pick(rng, COLORS, used.setdefault("color", set()))
    if weekday == "금요일":
        time_pool = _without_hot(TIMES, set(FRIDAY_HOT) | hot_used)
    else:
        time_pool = list(TIMES)
    time_of = _pick(rng, time_pool, used.setdefault("time", set()))
    direction = _pick(rng, DIRECTIONS, used.setdefault("dir", set()))
    food = _pick(rng, FOODS, used.setdefault("food", set()))
    poem = _pick(rng, POEMS, used.setdefault("poem", set()), remember=True)
    closer = _pick(rng, CLOSERS, used.setdefault("closer", set()), remember=True)
    layout = _pick(rng, LAYOUTS, used.setdefault("layout", set()))
    lucky_no = _pick(rng, LUCKY_NUMS, used.setdefault("number", set()))

    wflavor_pool = _without_hot(WEEKDAY_FLAVOR.get(weekday, [""]), hot_used) if weekday == "금요일" else list(WEEKDAY_FLAVOR.get(weekday, [""]))
    wflavor = _pick(rng, wflavor_pool, used.setdefault("wflavor", set()), remember=True)
    mflavor = _pick(rng, MONTH_FLAVOR.get(month, [""]), used.setdefault("mflavor", set()), remember=True)
    aside = _pick(rng, ASIDES, used.setdefault("aside", set()), remember=True)

    opener_pool = list(OPENERS) + list(WEEKDAY_OPENERS.get(weekday, ())) + list(MONTH_OPENERS.get(month, ()))
    if weekday == "금요일":
        opener_pool = _without_hot(opener_pool, hot_used)
    opener_t = _pick(rng, opener_pool, used.setdefault("opener", set()), remember=True)
    ctx = dict(
        date_kr=date_kr,
        weekday=weekday,
        mood=mood,
        headline=headline,
        month=month,
        day=day,
        theme=theme,
        eun_theme=eun_neun(theme),
        i_theme=i_ga(theme),
        theme_eul=eul_reul(theme),
        lunar=lunar,
        lunar_gwa=gwa_wa(lunar),
        tone=tone,
        kind_label=kind_label,
        weather=weather,
        weather_euro=euro(weather),
    )
    opener = _fmt_opener(opener_t, ctx)
    if weekday == "금요일" and _hot_in(opener) and _hot_in(wflavor):
        alt = _without_hot(WEEKDAY_FLAVOR.get(weekday, [""]), set(FRIDAY_HOT) | hot_used)
        if alt:
            wflavor = _pick(rng, alt, used.setdefault("wflavor", set()), remember=True)

    holiday_line = ""
    tags = day_info.get("tags") or []
    if tags:
        names = ", ".join(t["name"] for t in tags[:3])
        first = tags[0]["name"]
        hctx = dict(ctx, names=names, first=first, eul_first=eul_reul(first), eun_first=eun_neun(first))
        holiday_t = _pick(rng, HOLIDAY_LINES, used.setdefault("holiday_t", set()), remember=True)
        holiday_line = holiday_t.format(**hctx)

    lucky_line, lucky_bridge = _lucky_texts(
        rng, item, color_name, lucky_no, time_of, direction, food, used
    )
    bridge_pool = [
        f"{wflavor} {mflavor}, {tone_adv} 풀어 보겠습니다.",
        f"{tone} 시선이 오늘의 온도이고, {i_ga(theme)} 오늘의 방향입니다.",
        f"{eun_neun(theme)} 멀리 있지 않습니다. {tone_adv} 읽어 보겠습니다.",
        lucky_bridge,
        f"{aside} {wflavor} 오늘을 읽습니다.",
        f"{mflavor} {eun_neun(theme)} 실무가 됩니다.",
        f"{tone_adv} 말하면, {aside}",
    ]
    bridge = _pick(rng, bridge_pool, used.setdefault("bridge", set()), remember=True)
    extra_aside = "" if aside and aside in (bridge or "") else aside

    title_ctx = dict(
        theme=theme,
        theme_eul=eul_reul(theme),
        theme_eun=eun_neun(theme),
        weekday=weekday,
        weekday_eul=eul_reul(weekday),
        tone=tone,
        month=month,
        day=day,
        item=item,
        item_i=i_ga(item),
        item_eul=eul_reul(item),
        headline=headline,
        headline_eul=eul_reul(headline),
        headline_eun=eun_neun(headline),
        color=color_name,
        kind=kind_label,
        kind_i=i_ga(kind_label),
        lucky_no=lucky_no,
        food=food,
        food_gwa=gwa_wa(food),
        direction=direction,
        time=time_of,
    )
    title = None
    for _try in range(16):
        title_t = _pick(rng, TITLES, used.setdefault("title_t", set()))
        cand = title_t.format(**title_ctx)
        if _is_dull_title(cand, weekday, headline):
            continue
        if cand in used.setdefault("title", set()):
            continue
        title = cand
        used["title"].add(cand)
        break
    if title is None:
        title = f"{i_ga(item)} 먼저인 {weekday}"
        used.setdefault("title", set()).add(title)

    if layout == "classic":
        body = _join_paras(
            opener, holiday_line, bridge, extra_aside,
            work, love, money, health, people, caution,
            lucky_line, poem, closer,
        )
    elif layout == "letter":
        greet = _pick(rng, [
            f"{date_kr}의 당신에게.",
            f"{weekday}의 당신께.",
            f"지금 이 시각의 당신에게.",
            f"{date_kr}, 책상 위의 당신에게.",
            f"문을 연 {weekday}의 당신에게.",
        ], used.setdefault("greet", set()), remember=True)
        sign = _pick(rng, [
            "창가에서.",
            "오늘의 서명.",
            "당신이 이미 아는 이야기였기를.",
            "접어 두어도 됩니다.",
        ], used.setdefault("sign", set()), remember=True)
        body = (
            f"{greet}\n\n"
            f"{opener} {holiday_line}\n\n"
            f"{bridge}\n\n"
            f"{work}\n\n{love}\n\n{money}\n\n{health}\n\n"
            f"{people}\n{caution}\n\n"
            f"{extra_aside}\n{lucky_line}\n\n「{poem}」\n\n{closer}\n{sign}"
        )
    elif layout == "magazine":
        dek = f"{tone} 시선으로 본 {theme}."
        body = (
            f"「{poem}」\n\n"
            f"{dek}\n\n"
            f"{opener}\n{holiday_line}\n\n"
            f"{bridge}\n\n"
            f"{work}\n\n{love}\n\n"
            f"{money} {health}\n\n"
            f"{people}\n\n{caution}\n\n"
            f"{lucky_line}\n\n{extra_aside}\n{closer}"
        )
    elif layout == "whisper":
        body = (
            f"{opener} {bridge}\n\n"
            f"{holiday_line} {work} {love}\n\n"
            f"{money} {health}\n\n"
            f"{people} 그러니 {caution}\n\n"
            f"{lucky_line}\n\n{poem}\n{closer}"
        )
    elif layout == "bulletin":
        beats = [
            title, opener, holiday_line or f"{wflavor} {mflavor}".strip(),
            work, love, money, health, people, caution,
            lucky_line, poem, closer,
        ]
        body = "\n".join(f"■ {x}" for x in beats if x)
    elif layout == "recipe":
        body = (
            f"오늘의 조리법 · {theme}\n\n"
            f"{opener}\n{aside}\n\n"
            f"1. {health}\n"
            f"2. {work}\n"
            f"3. {love}\n"
            f"4. {money}\n"
            f"5. {people}\n"
            f"6. {caution}\n\n"
            f"{lucky_line}\n\n「{poem}」\n{closer}"
        )
    elif layout == "field-notes":
        body = (
            f"관찰하면, {opener}\n"
            f"결은 이렇습니다. {bridge}\n"
            f"—\n"
            f"{people}\n"
            f"{work}\n"
            f"{love}\n"
            f"{money}\n"
            f"{health}\n"
            f"다만 {caution}\n"
            f"—\n"
            f"{lucky_line}\n"
            f"{extra_aside} {poem}\n"
            f"{closer}"
        )
    else:
        body = " ".join(
            x for x in [
                opener, holiday_line, bridge, extra_aside, work, love, money, health,
                people, caution, lucky_line, poem, closer,
            ] if x
        )

    overlay_choices = [
        poem,
        f"{theme}, 오늘의 한 단어",
        f"{eul_reul(color_name)} 가까이",
        f"{eul_reul(item)} 챙길 것",
        f"{weekday}의 {theme}",
        f"{eul_reul(item)} 기억할 것",
    ]
    overlay = _pick(rng, overlay_choices, used.setdefault("overlay", set()))

    blob = title + "\n" + body + "\n" + overlay
    for bad in find_particle_bugs(blob):
        if bad.endswith("을"):
            stem = bad[:-1]
            repl = eul_reul(stem)
        elif bad.endswith("이") and bad[:-1] in {t[0] for t in TONES}:
            repl = bad[:-1] + " 시선이"
        elif bad.endswith("로") and not bad.endswith("으로"):
            repl = euro(bad[:-1])
        elif bad == "을(를)":
            continue
        else:
            continue
        title = title.replace(bad, repl)
        body = body.replace(bad, repl)
        overlay = overlay.replace(bad, repl)

    if weekday == "금요일":
        _note_friday_hot(used, title, body, opener, wflavor, time_of)

    return {
        "id": uid,
        "seed": seed_raw,
        "title": title,
        "body": body,
        "overlay_text": overlay,
        "poem": poem,
        "tone": tone,
        "theme": theme,
        "layout": layout,
        "lucky": {
            "item": item,
            "color": color_name,
            "color_hex": color_hex,
            "number": lucky_no,
            "time": time_of,
            "direction": direction,
            "food": food,
            "phrase": lucky_line,
        },
        "sections": {
            "work": work,
            "love": love,
            "money": money,
            "health": health,
            "people": people,
            "caution": caution,
        },
    }


def compose_batch(day_info: dict[str, Any], count: int) -> list[dict[str, Any]]:
    count = max(1, min(int(count), 7))
    used: dict[str, set] = {}
    out = []
    seen_bodies: set[str] = set()
    seen_items: set[str] = set()
    seen_phrases: set[str] = set()
    seen_titles: set[str] = set()
    last = None
    for i in range(count):
        picked = None
        for _attempt in range(16):
            f = compose_fortune(day_info, used)
            last = f
            item = f["lucky"]["item"]
            phrase = f["lucky"].get("phrase") or item
            if f["body"] in seen_bodies or item in seen_items or phrase in seen_phrases:
                continue
            if f["title"] in seen_titles or _is_dull_title(f["title"], day_info["weekday"], day_info["headline"]):
                continue
            seen_bodies.add(f["body"])
            seen_items.add(item)
            seen_phrases.add(phrase)
            seen_titles.add(f["title"])
            picked = f
            break
        out.append(picked or last)
    return out
