# 📚 영어 단어 시험 프로그램 (웹앱 버전)

중학교 영어 단어 학습을 위한 모바일 친화적 웹 애플리케이션입니다.

## 🌟 주요 기능

- **30문항 시험** - 매 차수마다 새로운 30개 단어
- **양방향 학습** - 한글→영어 / 영어→한글 전환 가능
- **차수 시스템** - 이전에 학습한 단어는 자동으로 제외
- **오답 관리** - 틀린 문제만 따로 재시험 가능
- **단어장 출력** - 모바일/PC에서 단어장 보기 및 인쇄
- **TTS 발음** - 영어 단어 발음 듣기 (Web Speech API)
- **모바일 최적화** - 터치 친화적 UI, 반응형 디자인
- **PostgreSQL 데이터베이스** - 시험 결과 영구 저장 ✅

## 🚀 빠른 시작

### 로컬 실행

```bash
# 패키지 설치
pip install -r requirements.txt

# 앱 실행
python app.py

# 브라우저에서 접속
# http://localhost:5000
```

### 클라우드 배포

자세한 배포 방법은 [DEPLOYMENT.md](DEPLOYMENT.md)를 참고하세요.

## 📱 사용 방법

1. **시험 시작** - "시험시작" 버튼 클릭
2. **답안 입력** - 질문에 맞는 답을 입력하고 제출
3. **발음 듣기** - 🎤 버튼으로 영어 발음 청취
4. **결과 확인** - 시험 완료 후 점수 및 오답 확인
5. **오답 재시험** - 틀린 문제만 다시 풀기
6. **다음 차수** - 새로운 단어로 다음 차수 진행

## 🛠️ 기술 스택

- **백엔드**: Flask (Python 3.11+)
- **데이터베이스**: PostgreSQL (자동 전환 지원)
- **프론트엔드**: HTML5, CSS3, JavaScript (Vanilla)
- **세션**: Flask-Session
- **배포**: Render.com (무료 + PostgreSQL)

## 📂 프로젝트 구조

```
영어단어시험웹/
├── app.py                 # Flask 서버
├── requirements.txt       # Python 패키지
├── render.yaml           # Render 배포 설정
├── data/
│   ├── words.csv         # 단어 데이터 (1800+ 단어)
│   ├── error_counts.json # 오답 추적
│   └── round_state.json  # 차수 진행 상태
├── templates/
│   └── index.html        # 메인 UI
└── static/
    ├── css/
    │   └── style.css     # 스타일
    └── js/
        └── app.js        # 프론트엔드 로직
```

## 📄 라이선스

MIT License

## 🙏 기여

버그 리포트 및 기능 제안은 Issues에 등록해주세요.

---

**데스크톱 버전**: Windows용 Tkinter GUI 버전은 `영단어시험.py` 파일을 참고하세요.


