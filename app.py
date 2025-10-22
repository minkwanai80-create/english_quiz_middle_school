import csv
import json
import os
import random
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional
from flask import Flask, render_template, request, jsonify, session
from flask_session import Session
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager

# 환경 변수 로드
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', os.urandom(24))

# 서버사이드 세션 설정
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_FILE_DIR'] = './flask_session'
app.config['SESSION_PERMANENT'] = False
Session(app)

# 데이터 경로
DATA_CSV_PATH = os.path.join("data", "words.csv")
ERROR_COUNTS_PATH = os.path.join("data", "error_counts.json")
SETTINGS_PATH = os.path.join("data", "settings.json")
ROUND_STATE_PATH = os.path.join("data", "round_state.json")

# PostgreSQL 연결 정보
DATABASE_URL = os.getenv('DATABASE_URL')
USE_POSTGRES = DATABASE_URL is not None

# 고정 설정
QUIZ_COUNT = 30


@dataclass
class Word:
    english: str
    korean: str
    ipa: str = ""
    error_count: int = 0


# ==================== 데이터베이스 관리 ====================

@contextmanager
def get_db_connection():
    """PostgreSQL 연결 컨텍스트 매니저"""
    if not USE_POSTGRES:
        yield None
        return
    
    conn = psycopg2.connect(DATABASE_URL)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_database():
    """PostgreSQL 데이터베이스 초기화"""
    if not USE_POSTGRES:
        return
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # 테이블 생성
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS error_counts (
                word_key VARCHAR(255) PRIMARY KEY,
                count INTEGER NOT NULL DEFAULT 0
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS round_state (
                id INTEGER PRIMARY KEY DEFAULT 1,
                current_round INTEGER NOT NULL DEFAULT 1,
                CHECK (id = 1)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS round_history (
                round_number INTEGER PRIMARY KEY,
                word_keys TEXT NOT NULL
            )
        """)
        
        # round_state 초기 레코드 삽입
        cursor.execute("""
            INSERT INTO round_state (id, current_round)
            VALUES (1, 1)
            ON CONFLICT (id) DO NOTHING
        """)
        
        conn.commit()
        cursor.close()


# ==================== 단어 로드 ====================

def load_words(csv_path: str) -> List[Word]:
    """CSV에서 단어 로드"""
    words: List[Word] = []
    if not os.path.exists(csv_path):
        return words
    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            eng = (row.get("english") or "").strip()
            kor = (row.get("korean") or "").strip()
            ipa = (row.get("ipa") or "").strip()
            if eng and kor:
                words.append(Word(english=eng, korean=kor, ipa=ipa))
    return words


# ==================== 오답 횟수 관리 ====================

def load_error_counts() -> Dict[str, int]:
    """오답 횟수 로드 (PostgreSQL 또는 파일)"""
    if USE_POSTGRES:
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor(cursor_factory=RealDictCursor)
                cursor.execute("SELECT word_key, count FROM error_counts")
                rows = cursor.fetchall()
                cursor.close()
                return {row['word_key']: row['count'] for row in rows}
        except Exception as e:
            print(f"Error loading error counts from DB: {e}")
            return {}
    else:
        # 파일 기반
        if not os.path.exists(ERROR_COUNTS_PATH):
            return {}
        try:
            with open(ERROR_COUNTS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return {str(k).lower(): int(v) for k, v in data.items()}
        except Exception:
            pass
        return {}


def save_error_counts(error_counts: Dict[str, int]) -> None:
    """오답 횟수 저장 (PostgreSQL 또는 파일)"""
    if USE_POSTGRES:
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                for word_key, count in error_counts.items():
                    cursor.execute("""
                        INSERT INTO error_counts (word_key, count)
                        VALUES (%s, %s)
                        ON CONFLICT (word_key)
                        DO UPDATE SET count = %s
                    """, (word_key, count, count))
                cursor.close()
        except Exception as e:
            print(f"Error saving error counts to DB: {e}")
    else:
        # 파일 기반
        try:
            os.makedirs(os.path.dirname(ERROR_COUNTS_PATH), exist_ok=True)
            with open(ERROR_COUNTS_PATH, "w", encoding="utf-8") as f:
                json.dump(error_counts, f, ensure_ascii=False, indent=2)
        except Exception:
            pass


# ==================== 차수 관리 ====================

def load_current_round() -> int:
    """현재 차수 로드 (PostgreSQL 또는 파일)"""
    if USE_POSTGRES:
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT current_round FROM round_state WHERE id = 1")
                row = cursor.fetchone()
                cursor.close()
                return row[0] if row else 1
        except Exception as e:
            print(f"Error loading current round from DB: {e}")
            return 1
    else:
        # 파일 기반
        if not os.path.exists(ROUND_STATE_PATH):
            return 1
        try:
            with open(ROUND_STATE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            return int(data.get("current_round", 1))
        except Exception:
            return 1


def save_current_round(round_num: int) -> None:
    """현재 차수 저장 (PostgreSQL 또는 파일)"""
    if USE_POSTGRES:
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE round_state
                    SET current_round = %s
                    WHERE id = 1
                """, (round_num,))
                cursor.close()
        except Exception as e:
            print(f"Error saving current round to DB: {e}")
    else:
        # 파일 기반
        try:
            os.makedirs(os.path.dirname(ROUND_STATE_PATH), exist_ok=True)
            history = load_round_history()
            with open(ROUND_STATE_PATH, "w", encoding="utf-8") as f:
                json.dump({
                    "current_round": int(round_num),
                    "round_history": history
                }, f, ensure_ascii=False, indent=2)
        except Exception:
            pass


def load_round_history() -> Dict[str, List[str]]:
    """차수별 단어 히스토리 로드 (PostgreSQL 또는 파일)"""
    if USE_POSTGRES:
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor(cursor_factory=RealDictCursor)
                cursor.execute("SELECT round_number, word_keys FROM round_history")
                rows = cursor.fetchall()
                cursor.close()
                history = {}
                for row in rows:
                    word_keys = json.loads(row['word_keys'])
                    history[str(row['round_number'])] = word_keys
                return history
        except Exception as e:
            print(f"Error loading round history from DB: {e}")
            return {}
    else:
        # 파일 기반
        if not os.path.exists(ROUND_STATE_PATH):
            return {}
        try:
            with open(ROUND_STATE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            history = data.get("round_history", {})
            return {str(k): v for k, v in history.items()}
        except Exception:
            return {}


def save_round_history(history: Dict[str, List[str]]) -> None:
    """차수별 단어 히스토리 저장 (PostgreSQL 또는 파일)"""
    if USE_POSTGRES:
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                for round_num, word_keys in history.items():
                    cursor.execute("""
                        INSERT INTO round_history (round_number, word_keys)
                        VALUES (%s, %s)
                        ON CONFLICT (round_number)
                        DO UPDATE SET word_keys = %s
                    """, (int(round_num), json.dumps(word_keys), json.dumps(word_keys)))
                cursor.close()
        except Exception as e:
            print(f"Error saving round history to DB: {e}")
    else:
        # 파일 기반
        try:
            os.makedirs(os.path.dirname(ROUND_STATE_PATH), exist_ok=True)
            current_round = load_current_round()
            with open(ROUND_STATE_PATH, "w", encoding="utf-8") as f:
                json.dump({
                    "current_round": current_round,
                    "round_history": history
                }, f, ensure_ascii=False, indent=2)
        except Exception:
            pass


# ==================== 단어 선택 로직 ====================

def get_words_for_round(words: List[Word], round_num: int, count: int) -> Tuple[List[Word], bool]:
    """현재 차수에 맞는 단어 선택 (이전 차수 단어 제외)"""
    history = load_round_history()
    
    # 이전 차수들에서 사용된 단어들 수집
    used_words = set()
    for r_num, word_list in history.items():
        r_num_int = int(r_num) if isinstance(r_num, str) else r_num
        if r_num_int < round_num:
            used_words.update(word_list)
    
    # 사용되지 않은 단어들 필터링
    available_words = [w for w in words if w.english.lower() not in used_words]
    
    if len(available_words) < count:
        if len(available_words) == 0:
            return [], True
        return available_words, True
    
    # 랜덤 선택
    return random.sample(available_words, count), False


def save_round_words(round_num: int, words: List[Word]) -> None:
    """현재 차수에 사용된 단어들을 저장"""
    word_keys = [w.english.lower() for w in words]
    history = load_round_history()
    history[str(round_num)] = word_keys
    save_round_history(history)


def normalize_answer(s: str) -> str:
    """답안 정규화"""
    return (s or "").strip().lower()


# 전역 단어 데이터
ALL_WORDS = load_words(DATA_CSV_PATH)


# ==================== Flask 라우트 ====================

@app.route('/')
def index():
    """메인 페이지"""
    return render_template('index.html')


@app.route('/api/init', methods=['GET'])
def api_init():
    """초기 데이터 로드"""
    current_round = load_current_round()
    error_counts = load_error_counts()
    
    # 세션 초기화
    session['quiz_items'] = []
    session['current_index'] = 0
    session['score'] = 0
    session['answers'] = []
    session['direction'] = session.get('direction', 'ko_to_en')
    
    storage_type = "PostgreSQL" if USE_POSTGRES else "File"
    
    return jsonify({
        'success': True,
        'current_round': current_round,
        'total_words': len(ALL_WORDS),
        'direction': session['direction'],
        'storage_type': storage_type
    })


@app.route('/api/start_quiz', methods=['POST'])
def api_start_quiz():
    """시험 시작"""
    data = request.get_json()
    direction = data.get('direction', 'ko_to_en')
    session['direction'] = direction
    
    current_round = load_current_round()
    words, insufficient = get_words_for_round(ALL_WORDS, current_round, QUIZ_COUNT)
    
    if not words:
        return jsonify({
            'success': False,
            'message': '모든 단어를 다 학습했습니다! 전체 초기화를 해주세요.'
        })
    
    # 단어를 딕셔너리로 변환하여 세션에 저장
    session['quiz_items'] = [
        {'english': w.english, 'korean': w.korean, 'ipa': w.ipa}
        for w in words
    ]
    session['current_index'] = 0
    session['score'] = 0
    session['answers'] = []
    session['is_wrong_only'] = False
    
    # 현재 차수에 단어 저장
    save_round_words(current_round, words)
    
    message = ""
    if insufficient:
        message = f"요청하신 {QUIZ_COUNT}개보다 부족합니다. 남은 {len(words)}개 단어로 시험을 진행합니다."
    
    return jsonify({
        'success': True,
        'total_questions': len(words),
        'message': message
    })


@app.route('/api/get_question', methods=['GET'])
def api_get_question():
    """현재 문제 가져오기"""
    quiz_items = session.get('quiz_items', [])
    current_index = session.get('current_index', 0)
    direction = session.get('direction', 'ko_to_en')
    
    if current_index >= len(quiz_items):
        return jsonify({
            'success': False,
            'finished': True
        })
    
    word = quiz_items[current_index]
    
    if direction == 'ko_to_en':
        question = word['korean']
    else:
        question = word['english']
    
    return jsonify({
        'success': True,
        'finished': False,
        'question': question,
        'english': word['english'],  # TTS용
        'ipa': word.get('ipa', ''),
        'question_number': current_index + 1,
        'total_questions': len(quiz_items),
        'remaining': len(quiz_items) - current_index - 1
    })


@app.route('/api/submit_answer', methods=['POST'])
def api_submit_answer():
    """답안 제출"""
    data = request.get_json()
    user_answer = data.get('answer', '')
    
    quiz_items = session.get('quiz_items', [])
    current_index = session.get('current_index', 0)
    direction = session.get('direction', 'ko_to_en')
    score = session.get('score', 0)
    answers = session.get('answers', [])
    
    if current_index >= len(quiz_items):
        return jsonify({'success': False, 'message': '이미 시험이 종료되었습니다.'})
    
    word = quiz_items[current_index]
    
    if direction == 'ko_to_en':
        correct_answer = normalize_answer(word['english'])
    else:
        correct_answer = normalize_answer(word['korean'])
    
    is_correct = normalize_answer(user_answer) == correct_answer
    
    if is_correct:
        score += 1
    
    # 답안 기록
    answers.append({
        'word': word,
        'user_answer': user_answer,
        'is_correct': is_correct
    })
    
    session['score'] = score
    session['answers'] = answers
    session['current_index'] = current_index + 1
    
    return jsonify({
        'success': True,
        'is_correct': is_correct,
        'correct_answer': word['english'] if direction == 'ko_to_en' else word['korean']
    })


@app.route('/api/skip', methods=['POST'])
def api_skip():
    """건너뛰기"""
    quiz_items = session.get('quiz_items', [])
    current_index = session.get('current_index', 0)
    answers = session.get('answers', [])
    
    if current_index >= len(quiz_items):
        return jsonify({'success': False})
    
    word = quiz_items[current_index]
    
    # 틀린 것으로 처리
    answers.append({
        'word': word,
        'user_answer': '',
        'is_correct': False
    })
    
    session['answers'] = answers
    session['current_index'] = current_index + 1
    
    return jsonify({'success': True})


@app.route('/api/reveal', methods=['POST'])
def api_reveal():
    """정답 보기"""
    quiz_items = session.get('quiz_items', [])
    current_index = session.get('current_index', 0)
    direction = session.get('direction', 'ko_to_en')
    answers = session.get('answers', [])
    
    if current_index >= len(quiz_items):
        return jsonify({'success': False})
    
    word = quiz_items[current_index]
    
    if direction == 'ko_to_en':
        answer = word['english']
    else:
        answer = word['korean']
    
    # 틀린 것으로 처리
    answers.append({
        'word': word,
        'user_answer': '',
        'is_correct': False
    })
    
    session['answers'] = answers
    session['current_index'] = current_index + 1
    
    return jsonify({
        'success': True,
        'answer': answer
    })


@app.route('/api/get_results', methods=['GET'])
def api_get_results():
    """결과 가져오기"""
    quiz_items = session.get('quiz_items', [])
    score = session.get('score', 0)
    answers = session.get('answers', [])
    direction = session.get('direction', 'ko_to_en')
    is_wrong_only = session.get('is_wrong_only', False)
    
    if not answers:
        return jsonify({'success': False, 'message': '시험 결과가 없습니다.'})
    
    # 오답 횟수 업데이트
    if not is_wrong_only:
        error_counts = load_error_counts()
        for ans in answers:
            if not ans['is_correct']:
                word_key = ans['word']['english'].lower()
                error_counts[word_key] = error_counts.get(word_key, 0) + 1
        save_error_counts(error_counts)
    
    total = len(answers)
    percentage = (score / total * 100) if total > 0 else 0
    
    # 결과 포맷팅
    results = []
    for idx, ans in enumerate(answers, start=1):
        word = ans['word']
        if direction == 'ko_to_en':
            question = word['korean']
            correct = word['english']
        else:
            question = word['english']
            correct = word['korean']
        
        results.append({
            'number': idx,
            'is_correct': ans['is_correct'],
            'question': question,
            'correct_answer': correct,
            'user_answer': ans['user_answer']
        })
    
    return jsonify({
        'success': True,
        'score': score,
        'total': total,
        'percentage': round(percentage, 1),
        'results': results
    })


@app.route('/api/retake_wrong', methods=['POST'])
def api_retake_wrong():
    """오답만 재시험"""
    answers = session.get('answers', [])
    
    # 틀린 문제만 추출
    wrong_items = [ans['word'] for ans in answers if not ans['is_correct']]
    
    if not wrong_items:
        return jsonify({
            'success': False,
            'message': '재시험할 오답이 없습니다.'
        })
    
    # 섞기
    random.shuffle(wrong_items)
    
    session['quiz_items'] = wrong_items
    session['current_index'] = 0
    session['score'] = 0
    session['answers'] = []
    session['is_wrong_only'] = True
    
    return jsonify({
        'success': True,
        'total_questions': len(wrong_items)
    })


@app.route('/api/next_round', methods=['POST'])
def api_next_round():
    """다음 차수로 이동"""
    current_round = load_current_round()
    new_round = current_round + 1
    save_current_round(new_round)
    
    return jsonify({
        'success': True,
        'new_round': new_round
    })


@app.route('/api/reset_all', methods=['POST'])
def api_reset_all():
    """전체 초기화"""
    try:
        if USE_POSTGRES:
            # PostgreSQL 데이터 초기화
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM error_counts")
                cursor.execute("DELETE FROM round_history")
                cursor.execute("UPDATE round_state SET current_round = 1 WHERE id = 1")
                cursor.close()
        else:
            # 파일 기반 초기화
            if os.path.exists(ERROR_COUNTS_PATH):
                os.remove(ERROR_COUNTS_PATH)
            if os.path.exists(ROUND_STATE_PATH):
                os.remove(ROUND_STATE_PATH)
        
        # 세션 초기화
        session.clear()
        
        return jsonify({
            'success': True,
            'message': '초기화가 완료되었습니다.'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'초기화 실패: {str(e)}'
        })


@app.route('/api/get_word_list', methods=['GET'])
def api_get_word_list():
    """현재 차수 단어 목록"""
    current_round = load_current_round()
    words, insufficient = get_words_for_round(ALL_WORDS, current_round, QUIZ_COUNT)
    error_counts = load_error_counts()
    
    word_list = []
    for idx, word in enumerate(words, start=1):
        word_key = word.english.lower()
        error_count = error_counts.get(word_key, 0)
        word_list.append({
            'number': idx,
            'english': word.english,
            'korean': word.korean,
            'ipa': word.ipa,
            'error_count': error_count
        })
    
    return jsonify({
        'success': True,
        'round': current_round,
        'words': word_list,
        'total': len(word_list)
    })


@app.route('/api/toggle_direction', methods=['POST'])
def api_toggle_direction():
    """출제 방향 토글"""
    current = session.get('direction', 'ko_to_en')
    new_direction = 'en_to_ko' if current == 'ko_to_en' else 'ko_to_en'
    session['direction'] = new_direction
    
    return jsonify({
        'success': True,
        'direction': new_direction
    })


if __name__ == '__main__':
    # 데이터 디렉토리 생성
    os.makedirs('data', exist_ok=True)
    os.makedirs('flask_session', exist_ok=True)
    
    # PostgreSQL 데이터베이스 초기화
    if USE_POSTGRES:
        print("📊 PostgreSQL 데이터베이스를 사용합니다.")
        init_database()
    else:
        print("📁 파일 기반 저장소를 사용합니다.")
    
    # 개발 서버 실행
    app.run(debug=True, host='0.0.0.0', port=5000)
