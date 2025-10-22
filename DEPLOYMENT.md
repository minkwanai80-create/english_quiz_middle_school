# 영어 단어 시험 프로그램 - 웹앱 배포 가이드

## 📱 개요

Tkinter 기반 Windows 데스크톱 프로그램을 Flask 웹앱으로 변환하여 스마트폰에서 사용할 수 있도록 만들었습니다.

**데이터 저장**: PostgreSQL 데이터베이스를 사용하여 시험 결과, 오답 횟수, 차수 진행 상황을 영구적으로 저장합니다. ✅

## 🚀 로컬 테스트

### 1. 패키지 설치

```bash
pip install -r requirements.txt
```

### 2. Flask 앱 실행

```bash
python app.py
```

### 3. 브라우저에서 접속

- PC: `http://localhost:5000`
- 모바일 (같은 Wi-Fi): `http://[PC의 IP 주소]:5000`

PC의 IP 주소 확인:
- Windows: `ipconfig` (IPv4 주소)
- Mac/Linux: `ifconfig` 또는 `ip addr`

## 🌐 Render.com 무료 배포

### 방법 1: GitHub 연동 (추천)

1. **GitHub 저장소 생성**
   - GitHub.com에서 새 저장소 생성
   - 로컬 프로젝트를 GitHub에 푸시

```bash
git init
git add .
git commit -m "Initial commit: Flask web app"
git remote add origin https://github.com/[사용자명]/[저장소명].git
git push -u origin main
```

2. **Render.com 계정 생성 및 연동**
   - https://render.com 접속
   - GitHub 계정으로 회원가입/로그인
   - "New +" 버튼 클릭 → "Web Service" 선택
   - GitHub 저장소 연결

3. **배포 설정**
   - Name: `english-quiz-app` (원하는 이름)
   - Environment: `Python 3`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app`
   - Plan: `Free`

4. **PostgreSQL 데이터베이스 자동 생성**
   - `render.yaml` 파일이 있으면 **자동으로 PostgreSQL 데이터베이스가 생성됩니다!**
   - 따로 설정할 필요 없음 ✅
   - 데이터베이스가 자동으로 웹 서비스에 연결됨

5. **배포 완료**
   - "Create Web Service" 클릭
   - 5-10분 후 배포 완료
   - 제공된 URL로 접속 (예: `https://english-quiz-app.onrender.com`)
   - 시험 결과가 PostgreSQL에 영구 저장됨! 🎉

### 방법 2: 직접 배포

1. **Render.com 계정 생성**
   - https://render.com 접속
   - 이메일로 회원가입

2. **프로젝트 압축**
   - 프로젝트 폴더를 ZIP으로 압축
   - `flask_session/`, `__pycache__/` 폴더는 제외

3. **Render Dashboard에서 배포**
   - "New +" → "Web Service"
   - "Deploy from Git" 대신 "Deploy without Git" 선택
   - ZIP 파일 업로드
   - 위와 동일하게 설정

## 📱 모바일에서 앱처럼 사용하기

### iOS (Safari)

1. Safari에서 웹앱 URL 접속
2. 하단 공유 버튼(📤) 탭
3. "홈 화면에 추가" 선택
4. 이름 설정 후 "추가" 탭
5. 홈 화면에 앱 아이콘이 생성됨

### Android (Chrome)

1. Chrome에서 웹앱 URL 접속
2. 우측 상단 메뉴(⋮) 탭
3. "홈 화면에 추가" 또는 "앱 설치" 선택
4. 이름 설정 후 "추가" 탭
5. 홈 화면에 앱 아이콘이 생성됨

## ⚙️ 주요 기능

- ✅ 30문항 시험
- ✅ 한글→영어 / 영어→한글 방향 전환
- ✅ 차수 시스템 (이전 차수 단어 제외)
- ✅ 오답 추적 및 재시험
- ✅ 단어장 출력
- ✅ TTS 발음 듣기 (Web Speech API)
- ✅ 모바일 반응형 UI
- ✅ 터치 친화적 디자인

## 🔧 기술 스택

- **백엔드**: Flask (Python)
- **프론트엔드**: HTML5, CSS3, JavaScript (Vanilla)
- **세션 관리**: Flask-Session (파일 기반)
- **배포**: Render.com (무료)
- **TTS**: Web Speech API

## 📝 주의사항

### Render.com 무료 플랜 제한

- ⚠️ 15분 미사용 시 슬립 모드 진입
- ⚠️ 슬립 후 첫 접속 시 10-15초 대기 시간
- ⚠️ 월 750시간 무료 (24시간 x 31일 = 744시간이므로 충분)
- ⚠️ 인터넷 연결 필수

### 데이터 영속성

✅ **PostgreSQL 데이터베이스 사용으로 모든 데이터가 영구 저장됩니다!**

- 오답 횟수 → PostgreSQL 테이블에 저장
- 차수 진행 상황 → PostgreSQL 테이블에 저장
- 재배포해도 데이터 유지 ✅
- 서버 재시작해도 데이터 유지 ✅

**로컬 개발 시**:
- PostgreSQL 없이 실행하면 자동으로 파일 기반 저장소 사용
- `data/` 폴더에 JSON 파일로 저장
- 배포하면 자동으로 PostgreSQL로 전환

## 🔄 업데이트 방법

### GitHub 연동 시

```bash
git add .
git commit -m "Update message"
git push
```

Render.com이 자동으로 재배포합니다.

### 직접 배포 시

1. Render Dashboard에서 프로젝트 선택
2. "Manual Deploy" → "Deploy latest commit"
3. 또는 새 ZIP 파일 업로드

## 🆘 문제 해결

### 앱이 실행되지 않음

1. Render Dashboard에서 "Logs" 확인
2. `requirements.txt` 패키지 버전 확인
3. `render.yaml` 설정 확인

### TTS가 작동하지 않음

- Web Speech API는 HTTPS에서만 작동 (Render는 자동 HTTPS)
- iOS Safari와 Chrome에서 잘 작동
- 일부 브라우저는 지원하지 않을 수 있음

### 데이터가 사라짐

✅ **이제 PostgreSQL을 사용하므로 데이터가 사라지지 않습니다!**

- 재배포해도 데이터 유지
- 서버 재시작해도 데이터 유지
- 안심하고 사용하세요!

**PostgreSQL 무료 플랜**:
- 1GB 저장 공간
- 1M rows 제한
- 90일 후 자동 삭제되지만 1-click으로 연장 가능

## 📞 지원

문제가 발생하면 GitHub Issues에 등록해주세요.

---

## 🎉 완료!

이제 어디서든 인터넷만 있으면 영어 단어 시험을 볼 수 있습니다!

**URL**: https://[your-app-name].onrender.com


