# PostgreSQL 데이터베이스 설정 가이드

## 📊 개요

이 앱은 **자동으로 PostgreSQL과 파일 기반 저장소를 전환**합니다:

- **로컬 개발**: 파일 기반 (DATABASE_URL 없음)
- **Render.com 배포**: PostgreSQL (DATABASE_URL 자동 제공)

## 🚀 Render.com 자동 설정

### `render.yaml` 파일로 완전 자동화

프로젝트에 `render.yaml` 파일이 포함되어 있어, GitHub 저장소를 연결하면 **자동으로**:

1. ✅ PostgreSQL 데이터베이스 생성
2. ✅ 웹 서비스와 데이터베이스 연결
3. ✅ 환경 변수 자동 설정

**아무것도 수동으로 설정할 필요 없습니다!**

## 📋 데이터베이스 스키마

앱 실행 시 자동으로 생성되는 테이블:

### 1. `error_counts` - 오답 횟수 추적

```sql
CREATE TABLE error_counts (
    word_key VARCHAR(255) PRIMARY KEY,  -- 단어 (소문자)
    count INTEGER NOT NULL DEFAULT 0    -- 오답 횟수
);
```

### 2. `round_state` - 현재 차수

```sql
CREATE TABLE round_state (
    id INTEGER PRIMARY KEY DEFAULT 1,
    current_round INTEGER NOT NULL DEFAULT 1,
    CHECK (id = 1)  -- 항상 1개 레코드만
);
```

### 3. `round_history` - 차수별 출제 단어

```sql
CREATE TABLE round_history (
    round_number INTEGER PRIMARY KEY,   -- 차수 번호
    word_keys TEXT NOT NULL             -- JSON 배열 (단어 목록)
);
```

## 🔧 로컬에서 PostgreSQL 사용하기 (선택사항)

로컬에서도 PostgreSQL을 사용하고 싶다면:

### 1. PostgreSQL 설치

- Windows: https://www.postgresql.org/download/windows/
- Mac: `brew install postgresql`
- Linux: `sudo apt-get install postgresql`

### 2. 데이터베이스 생성

```bash
psql -U postgres
CREATE DATABASE english_quiz;
CREATE USER english_quiz_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE english_quiz TO english_quiz_user;
\q
```

### 3. `.env` 파일 생성

프로젝트 루트에 `.env` 파일 생성:

```env
DATABASE_URL=postgresql://english_quiz_user:your_password@localhost/english_quiz
SECRET_KEY=your-secret-key-here
```

### 4. 앱 실행

```bash
python app.py
```

PostgreSQL 연결 메시지가 표시됩니다:
```
📊 PostgreSQL 데이터베이스를 사용합니다.
```

## 🔄 파일 기반 ↔ PostgreSQL 전환

### 파일 기반 → PostgreSQL 마이그레이션

1. **데이터 백업** (선택사항)
   ```bash
   cp -r data/ data_backup/
   ```

2. **DATABASE_URL 환경 변수 설정**
   - `.env` 파일에 DATABASE_URL 추가
   - 또는 Render.com에 배포

3. **앱 실행**
   - 자동으로 PostgreSQL 테이블 생성
   - 기존 파일 데이터는 그대로 유지 (안전)

### PostgreSQL → 파일 기반 (롤백)

1. **DATABASE_URL 제거**
   - `.env` 파일에서 DATABASE_URL 삭제
   - 또는 환경 변수 제거

2. **앱 실행**
   - 자동으로 파일 기반 모드로 전환
   - `data/` 폴더의 JSON 파일 사용

## 📊 데이터 확인

### Render.com Dashboard

1. Render Dashboard → 데이터베이스 선택
2. "Shell" 탭 → SQL 쿼리 실행

```sql
-- 오답 통계
SELECT * FROM error_counts ORDER BY count DESC LIMIT 10;

-- 현재 차수
SELECT * FROM round_state;

-- 차수별 단어 수
SELECT round_number, LENGTH(word_keys) - LENGTH(REPLACE(word_keys, ',', '')) + 1 as word_count
FROM round_history
ORDER BY round_number;
```

### 로컬 PostgreSQL

```bash
psql -U english_quiz_user -d english_quiz

-- 테이블 목록
\dt

-- 데이터 조회
SELECT * FROM error_counts LIMIT 10;
SELECT * FROM round_state;
SELECT * FROM round_history;

-- 종료
\q
```

## 🔒 보안

### 프로덕션 환경

- ✅ Render.com이 자동으로 안전한 비밀번호 생성
- ✅ SSL/TLS 암호화 연결
- ✅ 환경 변수로 DATABASE_URL 관리
- ✅ `.env` 파일은 `.gitignore`로 제외

### 로컬 개발

- ⚠️ 실제 비밀번호 사용 금지
- ⚠️ `.env` 파일 Git에 커밋하지 말 것
- ⚠️ `env.example` 파일만 공유

## 🆘 문제 해결

### PostgreSQL 연결 오류

**증상**: `psycopg2.OperationalError`

**해결**:
1. DATABASE_URL이 올바른지 확인
2. PostgreSQL 서버가 실행 중인지 확인
3. 방화벽 설정 확인

**임시 해결**: DATABASE_URL을 제거하고 파일 기반으로 실행

### 테이블이 생성되지 않음

**해결**:
1. 앱 로그 확인: `python app.py`
2. 데이터베이스 권한 확인
3. 수동으로 테이블 생성 (위 스키마 참고)

### 데이터 마이그레이션

**파일 → PostgreSQL 데이터 이동**:

현재는 수동 마이그레이션만 지원됩니다.
필요 시 스크립트를 별도로 작성해야 합니다.

**간단한 방법**:
1. 파일 기반으로 데이터 초기화
2. PostgreSQL로 전환
3. 처음부터 다시 학습

## 💡 팁

### 데이터 백업

**Render.com**:
- Dashboard → Database → Backups
- 매일 자동 백업 (무료 플랜은 7일 보관)

**로컬**:
```bash
pg_dump -U english_quiz_user english_quiz > backup.sql
```

### 데이터 복원

**Render.com**:
- Dashboard에서 백업 선택 후 복원

**로컬**:
```bash
psql -U english_quiz_user english_quiz < backup.sql
```

## 🎉 완료!

이제 앱이 PostgreSQL을 사용하여 모든 학습 데이터를 안전하게 저장합니다!

- ✅ 재배포해도 데이터 유지
- ✅ 서버 재시작해도 데이터 유지
- ✅ 안심하고 장기간 사용 가능


