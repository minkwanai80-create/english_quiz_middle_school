# 🚀 빠른 시작 가이드

## 1️⃣ 로컬에서 바로 사용하기 (Windows)

### 방법 A: 배치 파일 사용 (가장 쉬움)

```bash
start_local.bat
```

더블클릭만 하면 자동으로 서버가 시작됩니다!

### 방법 B: 직접 실행

```bash
# 1. 패키지 설치 (최초 1회)
pip install -r requirements.txt

# 2. 서버 실행
python app.py

# 3. 브라우저에서 접속
# http://localhost:5000
```

### 📱 모바일에서 접속하기

1. **PC와 모바일이 같은 Wi-Fi에 연결되어 있어야 합니다**

2. **PC의 IP 주소 확인**
   ```bash
   ipconfig
   ```
   - "IPv4 주소" 항목 확인 (예: 192.168.0.100)

3. **방화벽 허용** (Windows)
   - Windows Defender 방화벽에서 Python 허용
   - 또는 일시적으로 방화벽 끄기

4. **모바일 브라우저에서 접속**
   ```
   http://[PC의 IP 주소]:5000
   예: http://192.168.0.100:5000
   ```

5. **홈 화면에 추가** (앱처럼 사용)
   - iOS: Safari 공유 버튼 → "홈 화면에 추가"
   - Android: Chrome 메뉴 → "홈 화면에 추가"

---

## 2️⃣ 클라우드 배포 (Render.com - 무료)

PC를 켜두지 않아도 어디서든 사용할 수 있습니다!

✅ **PostgreSQL 데이터베이스 자동 연결** - 시험 결과가 영구 저장됩니다!

### 간단 배포 (5분 소요)

1. **Render.com 가입**
   - https://render.com 접속
   - GitHub 계정으로 가입

2. **GitHub 저장소 생성**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/[사용자명]/[저장소명].git
   git push -u origin main
   ```

3. **Render에서 배포**
   - Render Dashboard → "New +" → "Web Service"
   - GitHub 저장소 연결
   - 설정:
     - **Build Command**: `pip install -r requirements.txt`
     - **Start Command**: `gunicorn app:app`
     - **Plan**: Free
   - "Create Web Service" 클릭

4. **5-10분 후 배포 완료!**
   - 제공된 URL로 접속 (예: https://your-app.onrender.com)

### 주의사항

- ⚠️ 무료 플랜: 15분 미사용 시 슬립 모드
- ⚠️ 슬립 후 첫 접속 시 10-15초 대기
- ✅ 월 750시간 무료 (충분함)
- ✅ 자동 HTTPS 제공

자세한 내용은 [DEPLOYMENT.md](DEPLOYMENT.md)를 참고하세요.

---

## 3️⃣ 사용 방법

### 기본 사용

1. **시험 시작**
   - "시험시작" 버튼 클릭
   - 30문항 자동 생성

2. **문제 풀기**
   - 질문을 보고 답 입력
   - "제출" 버튼 클릭 또는 Enter

3. **발음 듣기**
   - 🎤 버튼: 현재 단어 발음
   - "자동 발음" 체크: 문제마다 자동 발음

4. **결과 확인**
   - 시험 완료 후 점수 및 오답 확인
   - 빨간색: 틀린 문제
   - 초록색: 맞은 문제

### 고급 기능

**출제 방향 전환**
- "한글 → 영어" 버튼 클릭
- "영어 → 한글"로 전환 가능

**오답 재시험**
- 시험 완료 후 "❌ 오답 재시험" 버튼
- 틀린 문제만 다시 풀기

**다음 차수**
- "🔄 다음 차수" 버튼
- 새로운 30개 단어로 이동
- 이전 단어는 자동 제외

**단어장 출력**
- "📄 단어장 출력" 버튼
- 현재 차수 단어 목록 보기
- 프린트 가능

**전체 초기화**
- "🔄 전체 초기화" 버튼
- 모든 진행 상황 삭제
- 처음부터 다시 시작

---

## 4️⃣ 문제 해결

### Flask를 찾을 수 없습니다

```bash
pip install -r requirements.txt
```

### 모바일에서 접속 안 됨

1. PC와 모바일이 같은 Wi-Fi에 연결되어 있는지 확인
2. Windows 방화벽에서 Python 허용
3. PC의 IP 주소를 정확히 입력했는지 확인

### TTS 발음이 안 됨

- HTTPS에서만 작동 (로컬은 localhost이므로 OK)
- Chrome, Safari 최신 버전 사용 권장
- iOS에서는 Safari 사용 권장

### 데이터가 사라짐 (Render 배포 시)

✅ **이제 PostgreSQL을 사용하므로 데이터가 사라지지 않습니다!**

- 재배포해도 시험 결과, 오답 횟수, 차수 진행 상황 모두 유지
- 안심하고 사용하세요!

---

## 📞 도움이 필요하신가요?

- [README.md](README.md) - 프로젝트 개요
- [DEPLOYMENT.md](DEPLOYMENT.md) - 상세 배포 가이드
- GitHub Issues - 버그 리포트 및 기능 제안

---

## 🎉 즐거운 학습 되세요!

**Tip**: 홈 화면에 추가하면 앱처럼 편하게 사용할 수 있습니다! 📱


