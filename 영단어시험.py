import csv
import json
import os
import random
import sys
import tempfile
import webbrowser
import threading
import time
from dataclasses import dataclass
from typing import List, Tuple, Dict

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

# TTS: Priority - Google TTS (best quality, simple) > SAPI > pyttsx3
_GTTS_AVAILABLE = False
_USE_SAPI = False
_TTS_AVAILABLE = False

try:
    from gtts import gTTS  # type: ignore
    import pygame  # type: ignore
    _GTTS_AVAILABLE = True
    _TTS_AVAILABLE = True
except Exception:
    pass

try:
    import win32com.client  # type: ignore
    _USE_SAPI = True
    _TTS_AVAILABLE = True
except Exception:
    try:
        import pyttsx3  # type: ignore
        _TTS_AVAILABLE = True
    except Exception:
        pass


DATA_CSV_PATH = os.path.join("data", "words.csv")
ERROR_COUNTS_PATH = os.path.join("data", "error_counts.json")
SETTINGS_PATH = os.path.join("data", "settings.json")
ROUND_STATE_PATH = os.path.join("data", "round_state.json")

# 고정 설정
QUIZ_COUNT = 30  # 문항 수 고정

# 색상 팔레트 (파스텔톤)
COLORS = {
    'bg': '#FFF8E7',  # 연한 크림색 배경
    'frame_bg': '#FFFBF0',  # 프레임 배경
    'button_start': '#B8E6B8',  # 연한 초록 (시작)
    'button_next': '#B8D8E6',  # 연한 파랑 (다음)
    'button_retry': '#FFD4B8',  # 연한 주황 (재시험)
    'button_reset': '#FFB8B8',  # 연한 빨강 (초기화)
    'button_print': '#E6B8FF',  # 연한 보라 (프린트)
    'text': '#333333',  # 어두운 텍스트
}


@dataclass
class Word:
    english: str
    korean: str
    ipa: str = ""
    error_count: int = 0


def load_words(csv_path: str) -> List[Word]:
    words: List[Word] = []
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"CSV not found: {csv_path}")
    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            eng = (row.get("english") or "").strip()
            kor = (row.get("korean") or "").strip()
            ipa = (row.get("ipa") or "").strip()
            if eng and kor:
                words.append(Word(english=eng, korean=kor, ipa=ipa))
    return words


class QuizApp:
    def __init__(self, root: tk.Tk, csv_path: str) -> None:
        self.root = root
        self.root.title("영어 단어 시험 프로그램")
        self.words: List[Word] = load_words(csv_path)
        if not self.words:
            messagebox.showerror("오류", "단어 데이터를 읽을 수 없습니다.")
            root.destroy()
            return

        # UI State
        self.direction_var = tk.StringVar(value="ko_to_en")  # ko_to_en or en_to_ko

        # Quiz State
        self.quiz_items: List[Word] = []
        self.current_index: int = 0
        self.score: int = 0
        self.answers: List[Tuple[Word, str, bool]] = []
        self.incorrect_items: List[Word] = []
        self.error_counts: Dict[str, int] = self._load_error_counts()

        # Round system
        self.current_round = self._load_current_round()
        self.round_history = self._load_round_history()
        self.test_completed = False

        # TTS Volume (0-500, 5배 증폭 가능) - 기본값 200으로 설정
        self.tts_volume_var = tk.IntVar(value=200)
        
        # TTS Rate (속도, -10 ~ 10, 0이 기본)
        self.tts_rate_var = tk.IntVar(value=0)

        # Load persisted settings
        self._load_settings()

        # TTS engines
        self.tts_engine = None
        self.sapi = None
        if _TTS_AVAILABLE and _USE_SAPI:
            try:
                self.sapi = win32com.client.Dispatch("SAPI.SpVoice")
            except Exception:
                self.sapi = None
        elif _TTS_AVAILABLE:
            try:
                self.tts_engine = pyttsx3.init()
            except Exception:
                self.tts_engine = None

        self._build_ui()
        self._update_round_button_texts()
        
        # TTS 엔진 안내
        if _GTTS_AVAILABLE:
            self.quiz_status_var.set("🎤 구글 네이티브 발음 사용 중 - 시험을 시작하세요!")
        elif _USE_SAPI:
            self.quiz_status_var.set("🎤 Windows 음성 사용 중 - 시험을 시작하세요.")
        else:
            self.quiz_status_var.set("시험을 시작하세요.")

    def _build_ui(self) -> None:
        # 메인 윈도우 배경색 설정
        self.root.configure(bg=COLORS['bg'])
        
        # Top controls frame - 단순화된 UI
        top = tk.Frame(self.root, bg=COLORS['bg'], padx=10, pady=10)
        top.pack(fill=tk.X)

        # 차수 표시
        self.round_var = tk.StringVar(value=f"현재 차수: {self.current_round}차")
        tk.Label(top, textvariable=self.round_var, 
                font=("Segoe UI", 16, "bold"),
                bg=COLORS['bg'], fg=COLORS['text']).pack(side=tk.LEFT, padx=(0, 20))

        # 출제 방향 토글 버튼
        self.direction_btn = tk.Button(top, text="한글 → 영어", 
                                       command=self.on_toggle_direction,
                                       width=15, font=("Segoe UI", 10),
                                       bg='#FFE5B4', relief=tk.RAISED, bd=2)
        self.direction_btn.pack(side=tk.LEFT, padx=5)
        
        # 주요 버튼들
        btn_frame = tk.Frame(top, bg=COLORS['bg'])
        btn_frame.pack(side=tk.LEFT, padx=(20, 10))
        
        # 시험시작 버튼
        self.quiz_start_btn = tk.Button(btn_frame, text=f"▶ 시험시작", 
                                        command=self.on_start_quiz,
                                        width=12, font=("Segoe UI", 10, "bold"),
                                        bg=COLORS['button_start'], 
                                        activebackground='#A0D8A0',
                                        relief=tk.RAISED, bd=2)
        self.quiz_start_btn.pack(side=tk.LEFT, padx=2)
        
        # 다음차수 버튼
        self.next_round_btn = tk.Button(btn_frame, text="🔄 다음 차수", 
                                        command=self.on_next_round, 
                                        state=tk.DISABLED,
                                        width=12, font=("Segoe UI", 10, "bold"),
                                        bg=COLORS['button_next'],
                                        activebackground='#A0C8D8',
                                        relief=tk.RAISED, bd=2)
        self.next_round_btn.pack(side=tk.LEFT, padx=2)
        
        # 오답 재시험 버튼
        self.wrong_retest_btn = tk.Button(btn_frame, text="❌ 오답 재시험", 
                                           command=self.on_retake_wrong_only, 
                                           state=tk.DISABLED,
                                           width=12, font=("Segoe UI", 10, "bold"),
                                           bg=COLORS['button_retry'],
                                           activebackground='#FFC0A0',
                                           relief=tk.RAISED, bd=2)
        self.wrong_retest_btn.pack(side=tk.LEFT, padx=2)

        # 오른쪽 버튼들
        right_btn_frame = tk.Frame(top, bg=COLORS['bg'])
        right_btn_frame.pack(side=tk.RIGHT, padx=5)
        
        # 프린트 버튼
        tk.Button(right_btn_frame, text="📄 단어장 출력", 
                  command=self.on_print_words,
                  width=12, font=("Segoe UI", 10, "bold"),
                  bg=COLORS['button_print'],
                  activebackground='#D0A0FF',
                  relief=tk.RAISED, bd=2).pack(side=tk.LEFT, padx=2)
        
        # 초기화 버튼
        tk.Button(right_btn_frame, text="🔄 전체 초기화", 
                  command=self.on_reset_all,
                  width=12, font=("Segoe UI", 9),
                  bg=COLORS['button_reset'],
                  activebackground='#FFA0A0',
                  relief=tk.RAISED, bd=2).pack(side=tk.LEFT, padx=2)

        # Separator
        tk.Frame(self.root, height=2, bg='#E0E0E0').pack(fill=tk.X, pady=5)

        # Quiz area
        quiz_frame = tk.LabelFrame(self.root, text="시험", 
                                   bg=COLORS['frame_bg'], fg=COLORS['text'],
                                   font=("Segoe UI", 12, "bold"),
                                   padx=15, pady=15)
        quiz_frame.pack(fill=tk.BOTH, expand=False, padx=10, pady=10)

        self.quiz_status_var = tk.StringVar(value="시험을 시작하세요.")
        tk.Label(quiz_frame, textvariable=self.quiz_status_var, 
                font=("Segoe UI", 11), bg=COLORS['frame_bg'], fg=COLORS['text']).pack(anchor=tk.W, pady=(0, 10))

        self.question_var = tk.StringVar(value="")
        self.question_label = tk.Label(quiz_frame, textvariable=self.question_var, 
                                       font=("Segoe UI", 32, "bold"),
                                       bg=COLORS['frame_bg'], fg='#0066CC')
        self.question_label.pack(anchor=tk.W, pady=(8, 4))

        entry_row = tk.Frame(quiz_frame, bg=COLORS['frame_bg'])
        entry_row.pack(fill=tk.X, pady=10)
        tk.Label(entry_row, text="답:", font=("Segoe UI", 16),
                bg=COLORS['frame_bg'], fg=COLORS['text']).pack(side=tk.LEFT)
        self.answer_var = tk.StringVar()
        self.answer_entry = tk.Entry(entry_row, textvariable=self.answer_var, 
                                     font=("Segoe UI", 28), bg='white', fg=COLORS['text'])
        self.answer_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        self.answer_entry.bind("<Return>", lambda e: self.on_submit())
        tk.Button(entry_row, text="제출", command=self.on_submit, width=8,
                 font=("Segoe UI", 12, "bold"), bg='#B8E6B8',
                 activebackground='#A0D8A0', relief=tk.RAISED, bd=2).pack(side=tk.LEFT)

        # TTS and volume controls
        tts_frame = tk.Frame(quiz_frame, bg=COLORS['frame_bg'])
        tts_frame.pack(fill=tk.X, pady=(10, 0))
        
        # TTS button and auto speak
        tts_btn_row = tk.Frame(tts_frame, bg=COLORS['frame_bg'])
        tts_btn_row.pack(fill=tk.X, pady=(0, 5))
        
        # 버튼 텍스트 (Google TTS 사용 시 다르게 표시)
        tts_btn_text = "🎤 구글 네이티브 발음" if _GTTS_AVAILABLE else "🔊 발음 듣기"
        self.tts_btn = tk.Button(tts_btn_row, text=tts_btn_text, command=self.on_speak, 
                                width=18, font=("Segoe UI", 10, "bold"),
                                bg='#FFE5CC', activebackground='#FFD4B8',
                                relief=tk.RAISED, bd=2)
        self.tts_btn.pack(side=tk.LEFT)
        if not _TTS_AVAILABLE:
            self.tts_btn.config(state=tk.DISABLED)
        self.auto_speak_var = tk.BooleanVar(value=False)
        tk.Checkbutton(tts_btn_row, text="자동 발음", variable=self.auto_speak_var,
                      bg=COLORS['frame_bg'], font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=10)

        # Volume slider (0-500, 5배 증폭!)
        volume_row = tk.Frame(tts_frame, bg=COLORS['frame_bg'])
        volume_row.pack(fill=tk.X)
        tk.Label(volume_row, text="볼륨:", bg=COLORS['frame_bg'], 
                font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT)
        volume_scale = tk.Scale(volume_row, from_=0, to=500, orient=tk.HORIZONTAL, 
                               variable=self.tts_volume_var, length=350,
                               bg=COLORS['frame_bg'], troughcolor='#FFD4B8',
                               font=("Segoe UI", 9))
        volume_scale.pack(side=tk.LEFT, padx=5)
        volume_label = tk.Label(volume_row, textvariable=self.tts_volume_var, width=4,
                               bg=COLORS['frame_bg'], font=("Segoe UI", 10, "bold"))
        volume_label.pack(side=tk.LEFT, padx=5)
        tk.Label(volume_row, text="(기본 200, 최대 500)", bg=COLORS['frame_bg'],
                font=("Segoe UI", 8), fg='#666').pack(side=tk.LEFT, padx=5)

        # Skip / Reveal buttons
        action_row = tk.Frame(quiz_frame, bg=COLORS['frame_bg'])
        action_row.pack(fill=tk.X, pady=(10, 0))
        tk.Button(action_row, text="⏭️ 건너뛰기", command=self.on_skip, width=12,
                 font=("Segoe UI", 10), bg='#E0E0E0',
                 activebackground='#D0D0D0', relief=tk.RAISED, bd=2).pack(side=tk.LEFT, padx=2)
        tk.Button(action_row, text="👀 정답 보기", command=self.on_reveal, width=12,
                 font=("Segoe UI", 10), bg='#FFE5CC',
                 activebackground='#FFD4B8', relief=tk.RAISED, bd=2).pack(side=tk.LEFT, padx=2)

        # Results area
        results_frame = tk.LabelFrame(self.root, text="결과", 
                                      bg=COLORS['frame_bg'], fg=COLORS['text'],
                                      font=("Segoe UI", 12, "bold"),
                                      padx=10, pady=10)
        results_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        # Text widget with scrollbar
        text_scroll_frame = tk.Frame(results_frame, bg=COLORS['frame_bg'])
        text_scroll_frame.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = tk.Scrollbar(text_scroll_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.results_text = tk.Text(text_scroll_frame, height=10, state=tk.DISABLED, 
                                   yscrollcommand=scrollbar.set,
                                   bg='white', fg=COLORS['text'],
                                   font=("Segoe UI", 10))
        self.results_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.results_text.tag_config("err", foreground="red", font=("Segoe UI", 10, "bold"))
        
        scrollbar.config(command=self.results_text.yview)
        
        btns_row = tk.Frame(results_frame, bg=COLORS['frame_bg'])
        btns_row.pack(anchor=tk.E, pady=4)
        self.retake_btn = tk.Button(btns_row, text="다시 시험", command=self.on_retake, 
                                    state=tk.DISABLED, width=12,
                                    font=("Segoe UI", 10, "bold"),
                                    bg=COLORS['button_start'],
                                    activebackground='#A0D8A0',
                                    relief=tk.RAISED, bd=2)
        self.retake_btn.pack(side=tk.RIGHT, padx=5)

    def on_toggle_direction(self) -> None:
        """출제 방향 토글"""
        current = self.direction_var.get()
        if current == "ko_to_en":
            self.direction_var.set("en_to_ko")
            self.direction_btn.config(text="영어 → 한글")
        else:
            self.direction_var.set("ko_to_en")
            self.direction_btn.config(text="한글 → 영어")
        self._save_settings()

    def on_reset_all(self) -> None:
        """전체 초기화"""
        ans = messagebox.askyesno("초기화 확인", 
            "정말 초기화하시겠습니까?\n(오답이력, 차수 진행 상태가 모두 삭제됩니다)")
        if not ans:
            return
        text = simpledialog.askstring("초기화 확인", "초기화 라고 입력하세요")
        if (text or "").strip() != "초기화":
            messagebox.showinfo("취소", "입력 불일치로 초기화를 취소했습니다.")
            return
        
        try:
            if os.path.exists(ERROR_COUNTS_PATH):
                os.remove(ERROR_COUNTS_PATH)
            if os.path.exists(ROUND_STATE_PATH):
                os.remove(ROUND_STATE_PATH)
            
            self.error_counts = {}
            self.current_round = 1
            self.round_history = {}
            self.test_completed = False
            self.round_var.set(f"현재 차수: {self.current_round}차")
            self._update_round_button_texts()
            messagebox.showinfo("완료", "초기화가 완료되었습니다.")
        except Exception as e:
            messagebox.showerror("오류", f"초기화 실패: {e}")

    def on_start_quiz(self) -> None:
        """시험 시작"""
        items, insufficient = self._get_words_for_round(QUIZ_COUNT)
        self.quiz_items = items
        
        if not items:
            messagebox.showwarning("경고", "출제할 단어가 없습니다.")
            return

        # Reset quiz state
        self.current_index = 0
        self.score = 0
        self.answers = []
        self.incorrect_items = []
        self._is_wrong_only_quiz = False
        self.test_completed = False
        self.results_text.configure(state=tk.NORMAL)
        self.results_text.delete("1.0", tk.END)
        self.results_text.configure(state=tk.DISABLED)
        self.retake_btn.configure(state=tk.DISABLED)
        self.next_round_btn.configure(state=tk.DISABLED)
        self.wrong_retest_btn.configure(state=tk.DISABLED)

        self.quiz_status_var.set(f"총 {len(self.quiz_items)}문항")
        self._save_settings()
        self._show_current_question()

    def _show_current_question(self) -> None:
        """현재 문제 표시"""
        if self.current_index >= len(self.quiz_items):
            self._end_quiz()
            return
        
        w = self.quiz_items[self.current_index]
        direction = self.direction_var.get()
        
        if direction == "ko_to_en":
            self.question_var.set(f"{self.current_index+1}. {w.korean}")
        else:  # en_to_ko
            self.question_var.set(f"{self.current_index+1}. {w.english}")
        
        # Progress text
        total = len(self.quiz_items)
        remaining = total - self.current_index - 1
        self.quiz_status_var.set(f"문항 진행: {self.current_index+1}/{total} | 남은: {remaining}")
        self.answer_var.set("")
        self.answer_entry.focus_set()
        
        if self.auto_speak_var.get():
            self.on_speak()

    @staticmethod
    def _normalize_answer(s: str) -> str:
        return (s or "").strip().lower()

    def on_submit(self) -> None:
        """답안 제출"""
        if self.current_index >= len(self.quiz_items):
            return
        
        w = self.quiz_items[self.current_index]
        user = self._normalize_answer(self.answer_var.get())
        direction = self.direction_var.get()
        
        if direction == "ko_to_en":
            correct = self._normalize_answer(w.english)
        else:  # en_to_ko
            correct = self._normalize_answer(w.korean)
        
        is_ok = user == correct
        if is_ok:
            self.score += 1
        else:
            self.incorrect_items.append(w)
        
        self.answers.append((w, self.answer_var.get(), is_ok))
        self.current_index += 1
        self._show_current_question()

    def _end_quiz(self) -> None:
        """시험 종료"""
        total = len(self.quiz_items)
        self.quiz_status_var.set(f"채점 완료: {self.score} / {total} 정답")
        
        # Save round words for regular quiz
        if not hasattr(self, '_is_wrong_only_quiz') or not self._is_wrong_only_quiz:
            self._save_round_words(self.quiz_items)
            self.test_completed = True
            self.wrong_retest_btn.configure(state=tk.NORMAL)

        # Update error counts and persist
        wrong_words = [w for (w, user, ok) in self.answers if not ok]
        for w in wrong_words:
            key = w.english.lower()
            self.error_counts[key] = self.error_counts.get(key, 0) + 1
        self._save_error_counts()

        # Render results with red highlights for wrong items
        direction = self.direction_var.get()
        self.results_text.configure(state=tk.NORMAL)
        self.results_text.delete("1.0", tk.END)
        header = f"점수: {self.score} / {total} ({self.score/total*100:.1f}%)\n\n"
        self.results_text.insert(tk.END, header)
        
        for idx, (w, user, ok) in enumerate(self.answers, start=1):
            if direction == "ko_to_en":
                q = w.korean
                a = w.english
            else:  # en_to_ko
                q = w.english
                a = w.korean
            
            prefix = f"{idx}. ["
            self.results_text.insert(tk.END, prefix)
            if ok:
                self.results_text.insert(tk.END, "O")
            else:
                self.results_text.insert(tk.END, "X", ("err",))
            self.results_text.insert(tk.END, "] 질문: ")
            if ok:
                self.results_text.insert(tk.END, q)
            else:
                self.results_text.insert(tk.END, q, ("err",))
            self.results_text.insert(tk.END, " | 정답: ")
            if ok:
                self.results_text.insert(tk.END, a)
            else:
                self.results_text.insert(tk.END, a, ("err",))
            self.results_text.insert(tk.END, " | 입력: ")
            if ok:
                self.results_text.insert(tk.END, user)
            else:
                self.results_text.insert(tk.END, user, ("err",))
            self.results_text.insert(tk.END, "\n")
        
        self.results_text.configure(state=tk.DISABLED)
        self.retake_btn.configure(state=tk.NORMAL)
        self.question_var.set("시험 종료")
        
        # If this was a wrong-only quiz and test was completed, enable next round button
        if hasattr(self, '_is_wrong_only_quiz') and self._is_wrong_only_quiz and self.test_completed:
            self.next_round_btn.configure(state=tk.NORMAL)
            self.wrong_retest_btn.configure(state=tk.DISABLED)

    def on_retake(self) -> None:
        """다시 시험"""
        self.on_start_quiz()

    def on_retake_wrong_only(self) -> None:
        """오답만 다시"""
        wrong = [w for (w, user, ok) in self.answers if not ok]
        if not wrong:
            messagebox.showinfo("안내", "재시험할 오답이 없습니다.\n다음 차수로 이동하세요!")
            # Enable next round button
            self.next_round_btn.configure(state=tk.NORMAL)
            self.wrong_retest_btn.configure(state=tk.DISABLED)
            return
        
        self.quiz_items = list(wrong)
        random.shuffle(self.quiz_items)
        
        self.current_index = 0
        self.score = 0
        self.answers = []
        self.incorrect_items = []
        self._is_wrong_only_quiz = True
        self.results_text.configure(state=tk.NORMAL)
        self.results_text.delete("1.0", tk.END)
        self.results_text.configure(state=tk.DISABLED)
        self.retake_btn.configure(state=tk.DISABLED)
        
        self.quiz_status_var.set(f"총 {len(self.quiz_items)}문항 (오답 재시험)")
        self._show_current_question()

    def on_speak(self) -> None:
        """발음 듣기 - Google TTS로 완벽한 네이티브 발음"""
        if not _TTS_AVAILABLE:
            return
        if self.current_index >= len(self.quiz_items):
            return
        
        w = self.quiz_items[self.current_index]
        
        # 영어 단어를 읽어줌 (방향에 관계없이)
        text_to_speak = w.english
        
        # 볼륨 설정 (0-300, 최대 3배 증폭)
        volume = self.tts_volume_var.get()
        
        # Google TTS 사용 (최우선)
        if _GTTS_AVAILABLE:
            try:
                # 별도 스레드에서 실행
                thread = threading.Thread(target=self._speak_gtts, args=(text_to_speak, volume))
                thread.daemon = True
                thread.start()
                return
            except Exception as e:
                print(f"gTTS error: {e}")  # 디버깅용
                pass  # 실패 시 백업 방법 사용
        
        # 백업 1: SAPI
        if _USE_SAPI and self.sapi is not None:
            try:
                self.sapi.Volume = min(volume, 100)
                self.sapi.Rate = -1  # 약간 느리게
                self.sapi.Speak(text_to_speak)
                return
            except Exception:
                pass
        
        # 백업 2: pyttsx3
        try:
            engine = pyttsx3.init()
            engine.setProperty('volume', min(volume / 100.0, 3.0))
            
            # 영어 음성 찾기
            voices = engine.getProperty('voices')
            if voices:
                for voice in voices:
                    if 'english' in voice.name.lower() or 'zira' in voice.name.lower() or 'david' in voice.name.lower():
                        engine.setProperty('voice', voice.id)
                        break
            
            engine.say(text_to_speak)
            engine.runAndWait()
            try:
                engine.stop()
            except Exception:
                pass
        except Exception:
            pass
    
    def _speak_gtts(self, text: str, volume: int) -> None:
        """Google TTS로 발음 (별도 스레드에서 실행) - 5배 증폭 가능"""
        tmp_path = None
        try:
            print(f"🎤 Google TTS 시작: '{text}', 볼륨: {volume}")
            
            # Google TTS 생성 (미국 영어)
            tts = gTTS(text=text, lang='en', tld='us', slow=False)
            
            # 임시 파일에 저장
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
                tmp_path = tmp_file.name
            
            tts.save(tmp_path)
            print(f"✅ MP3 파일 생성: {tmp_path}")
            
            # pygame으로 재생
            try:
                # pygame 초기화
                if not pygame.mixer.get_init():
                    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
                    print("✅ Pygame 초기화 완료")
                
                # 볼륨 설정 (0.0 ~ 5.0, 최대 5배 증폭!)
                volume_level = min(volume / 100.0, 5.0)
                pygame.mixer.music.load(tmp_path)
                pygame.mixer.music.set_volume(volume_level)
                pygame.mixer.music.play()
                
                print(f"🔊 재생 중... 볼륨: {volume_level:.2f}")
                
                # 재생 완료 대기
                while pygame.mixer.music.get_busy():
                    pygame.time.Clock().tick(10)
                
                pygame.mixer.music.unload()
                print("✅ 재생 완료")
                
            except Exception as e:
                print(f"⚠️ Pygame error: {e}")
                # pygame 실패 시 기본 플레이어로 재생
                try:
                    print("📢 Windows Media Player로 재생...")
                    os.startfile(tmp_path)
                    time.sleep(2)  # 재생 시간 대기
                except Exception as e2:
                    print(f"⚠️ 기본 플레이어 error: {e2}")
            
            # 임시 파일 삭제 (약간 지연 후)
            try:
                time.sleep(0.5)
                if tmp_path and os.path.exists(tmp_path):
                    os.unlink(tmp_path)
                    print("🗑️ 임시 파일 삭제 완료")
            except Exception:
                pass
                
        except Exception as e:
            print(f"❌ gTTS 전체 오류: {e}")
            # 오류 상세 출력
            import traceback
            traceback.print_exc()
            pass

    def on_skip(self) -> None:
        """건너뛰기"""
        if self.current_index >= len(self.quiz_items):
            return
        self.answers.append((self.quiz_items[self.current_index], self.answer_var.get(), False))
        self.incorrect_items.append(self.quiz_items[self.current_index])
        self.current_index += 1
        self._show_current_question()

    def on_reveal(self) -> None:
        """정답 보기"""
        if self.current_index >= len(self.quiz_items):
            return
        
        w = self.quiz_items[self.current_index]
        direction = self.direction_var.get()
        
        if direction == "ko_to_en":
            answer = w.english
        else:  # en_to_ko
            answer = w.korean
        
        # 정답을 보는 순간 틀린 것으로 처리
        messagebox.showinfo("정답", f"정답: {answer}")
        
        self.incorrect_items.append(w)
        self.answers.append((w, self.answer_var.get(), False))
        self.current_index += 1
        self._show_current_question()

    def on_next_round(self) -> None:
        """다음 차수로 이동"""
        if not self.test_completed:
            messagebox.showwarning("경고", "현재 차수 시험을 완료한 후 다음 차수로 이동할 수 있습니다.")
            return
        
        self.current_round += 1
        self._save_current_round(self.current_round)
        self.round_var.set(f"현재 차수: {self.current_round}차")
        self.test_completed = False
        
        self._update_round_button_texts()
        self.next_round_btn.configure(state=tk.DISABLED)
        
        messagebox.showinfo("차수 변경", f"{self.current_round}차로 이동했습니다.")
    
    def on_print_words(self) -> None:
        """현재 차수 단어 출력 (2단 레이아웃으로 A4 1장에 맞춤)"""
        items, insufficient = self._get_words_for_round(QUIZ_COUNT)
        
        if not items:
            messagebox.showinfo("안내", "출력할 단어가 없습니다.")
            return
        
        # 2단으로 나누기 (왼쪽 15개, 오른쪽 15개)
        mid = len(items) // 2 + (len(items) % 2)
        left_items = items[:mid]
        right_items = items[mid:]
        
        # HTML 생성 (2단 테이블)
        html_rows: List[str] = []
        html_rows.append("<div style='display: flex; gap: 10px;'>")
        
        # 왼쪽 테이블
        html_rows.append("<table border=1 cellpadding=6 cellspacing=0 style='border-collapse:collapse;font-family:sans-serif;width:49%;'>")
        html_rows.append("<tr style='background-color:#FFE5B4;'><th style='width:7%'>#</th><th style='width:28%'>영어</th><th style='width:32%'>발음</th><th style='width:33%'>한글</th></tr>")
        
        for idx, w in enumerate(left_items, start=1):
            ipa_display = (w.ipa[:25] + '..') if w.ipa and len(w.ipa) > 25 else (w.ipa if w.ipa else "")
            key = w.english.lower()
            errs = self.error_counts.get(key, 0)
            error_mark = f" ❌{errs}" if errs > 0 else ""
            row_color = "#FFFBF0" if idx % 2 == 0 else "#FFF8E7"
            
            html_rows.append(
                f"<tr style='background-color:{row_color};'>"
                f"<td style='text-align:center;'>{idx}</td>"
                f"<td><b style='color:#0066CC;'>{w.english}</b>{error_mark}</td>"
                f"<td style='color:#666;'>{ipa_display}</td>"
                f"<td>{w.korean}</td>"
                f"</tr>"
            )
        
        html_rows.append("</table>")
        
        # 오른쪽 테이블
        html_rows.append("<table border=1 cellpadding=6 cellspacing=0 style='border-collapse:collapse;font-family:sans-serif;width:49%;'>")
        html_rows.append("<tr style='background-color:#FFE5B4;'><th style='width:7%'>#</th><th style='width:28%'>영어</th><th style='width:32%'>발음</th><th style='width:33%'>한글</th></tr>")
        
        for idx, w in enumerate(right_items, start=mid+1):
            ipa_display = (w.ipa[:25] + '..') if w.ipa and len(w.ipa) > 25 else (w.ipa if w.ipa else "")
            key = w.english.lower()
            errs = self.error_counts.get(key, 0)
            error_mark = f" ❌{errs}" if errs > 0 else ""
            row_color = "#FFFBF0" if idx % 2 == 0 else "#FFF8E7"
            
            html_rows.append(
                f"<tr style='background-color:{row_color};'>"
                f"<td style='text-align:center;'>{idx}</td>"
                f"<td><b style='color:#0066CC;'>{w.english}</b>{error_mark}</td>"
                f"<td style='color:#666;'>{ipa_display}</td>"
                f"<td>{w.korean}</td>"
                f"</tr>"
            )
        
        html_rows.append("</table>")
        html_rows.append("</div>")
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset='utf-8' />
<title>{self.current_round}차 단어장</title>
<style>
body {{ margin: 8mm; font-family: 'Malgun Gothic', system-ui, -apple-system, Segoe UI, sans-serif; background-color: #FFF8E7; }}
h2 {{ color: #0066CC; text-align: center; font-size: 20px; margin: 5px 0 10px 0; }}
button {{ padding: 10px 20px; margin-bottom: 10px; font-size: 14px; background-color: #B8E6B8; border: none; border-radius: 5px; cursor: pointer; }}
button:hover {{ background-color: #A0D8A0; }}
@page {{ size: A4 landscape; margin: 8mm; }}
@media print {{ 
    button {{ display: none; }} 
    body {{ background-color: white; }}
}}
th, td {{ word-break: break-word; text-align: left; padding: 6px 8px; }}
th {{ background-color: #FFE5B4; font-weight: bold; font-size: 11px; }}
table {{ box-shadow: 0 2px 4px rgba(0,0,0,0.1); font-size: 11px; }}
p {{ text-align: center; color: #666; font-size: 11px; margin: 5px 0 10px 0; }}
.container {{ display: flex; gap: 15px; justify-content: space-between; }}
</style>
</head>
<body>
<button onclick="window.print()">🖨️ 인쇄하기</button>
<h2>📚 {self.current_round}차 단어장 - 총 {len(items)}개</h2>
<p>❌ = 이전에 틀린 횟수</p>
""" + "\n".join(html_rows) + "\n</body>\n</html>\n"
        
        try:
            with tempfile.NamedTemporaryFile("w", delete=False, suffix=".html", encoding="utf-8") as tf:
                tf.write(html)
                temp_path = tf.name
            webbrowser.open(f"file:///{temp_path}")
            messagebox.showinfo("완료", "단어장이 브라우저에서 열렸습니다.\n인쇄 버튼을 눌러 출력하세요!")
        except Exception as e:
            messagebox.showerror("오류", f"출력용 파일 생성 실패: {e}")
    
    def _update_round_button_texts(self) -> None:
        """차수 관련 버튼 텍스트 업데이트"""
        if hasattr(self, 'quiz_start_btn'):
            self.quiz_start_btn.configure(text=f"▶ 시험시작")
        if hasattr(self, 'round_var'):
            self.round_var.set(f"현재 차수: {self.current_round}차")

    def _get_words_for_round(self, count: int) -> Tuple[List[Word], bool]:
        """현재 차수에 맞는 단어들을 선택 (이전 차수 단어 제외)"""
        # 이전 차수들에서 사용된 단어들 수집
        used_words = set()
        for round_num, words in self.round_history.items():
            round_num_int = int(round_num) if isinstance(round_num, str) else round_num
            if round_num_int < self.current_round:
                used_words.update(words)
        
        # 사용되지 않은 단어들 필터링
        available_words = [w for w in self.words if w.english.lower() not in used_words]
        
        if len(available_words) < count:
            # 부족한 경우
            if len(available_words) == 0:
                messagebox.showwarning(
                    "단어 부족", 
                    f"모든 단어를 다 학습했습니다!\n처음부터 다시 시작하려면 '전체 초기화'를 누르세요."
                )
                return [], True
            
            insufficient = count - len(available_words)
            messagebox.showwarning(
                "단어 부족", 
                f"요청하신 {count}개보다 {insufficient}개 부족합니다.\n"
                f"남은 {len(available_words)}개 단어로 시험을 진행합니다."
            )
            return available_words, True
        
        # 랜덤 선택
        return random.sample(available_words, count), False

    def _save_round_words(self, words: List[Word]) -> None:
        """현재 차수에 사용된 단어들을 저장"""
        word_keys = [w.english.lower() for w in words]
        self.round_history[str(self.current_round)] = word_keys
        self._save_round_history()

    # Settings persistence
    def _load_settings(self) -> None:
        try:
            if os.path.exists(SETTINGS_PATH):
                with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                direction = data.get("direction")
                volume = data.get("tts_volume")
                rate = data.get("tts_rate")
                
                if direction in ("ko_to_en", "en_to_ko"):
                    self.direction_var.set(direction)
                    if hasattr(self, 'direction_btn'):
                        if direction == "ko_to_en":
                            self.direction_btn.config(text="한글 → 영어")
                        else:
                            self.direction_btn.config(text="영어 → 한글")
                
                if isinstance(volume, int) and 0 <= volume <= 500:
                    self.tts_volume_var.set(volume)
                
                if isinstance(rate, int) and -10 <= rate <= 10:
                    self.tts_rate_var.set(rate)
        except Exception:
            pass

    def _save_settings(self) -> None:
        try:
            os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
            with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
                json.dump({
                    "direction": self.direction_var.get(),
                    "tts_volume": int(self.tts_volume_var.get()),
                    "tts_rate": int(self.tts_rate_var.get())
                }, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    # Error count persistence
    def _load_error_counts(self) -> Dict[str, int]:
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

    def _save_error_counts(self) -> None:
        try:
            os.makedirs(os.path.dirname(ERROR_COUNTS_PATH), exist_ok=True)
            with open(ERROR_COUNTS_PATH, "w", encoding="utf-8") as f:
                json.dump(self.error_counts, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    # Round system methods
    def _load_current_round(self) -> int:
        if not os.path.exists(ROUND_STATE_PATH):
            return 1
        try:
            with open(ROUND_STATE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            return int(data.get("current_round", 1))
        except Exception:
            return 1

    def _save_current_round(self, round_num: int) -> None:
        try:
            os.makedirs(os.path.dirname(ROUND_STATE_PATH), exist_ok=True)
            with open(ROUND_STATE_PATH, "w", encoding="utf-8") as f:
                json.dump({"current_round": int(round_num)}, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _load_round_history(self) -> Dict[str, List[str]]:
        if not os.path.exists(ROUND_STATE_PATH):
            return {}
        try:
            with open(ROUND_STATE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            history = data.get("round_history", {})
            # Ensure all keys are strings
            return {str(k): v for k, v in history.items()}
        except Exception:
            return {}

    def _save_round_history(self) -> None:
        try:
            os.makedirs(os.path.dirname(ROUND_STATE_PATH), exist_ok=True)
            data = {
                "current_round": self.current_round,
                "round_history": self.round_history
            }
            with open(ROUND_STATE_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass


def main() -> int:
    try:
        os.makedirs("data", exist_ok=True)
        root = tk.Tk()
        app = QuizApp(root, DATA_CSV_PATH)
        root.geometry("900x750")
        root.mainloop()
        return 0
    except Exception as e:
        messagebox.showerror("오류", str(e))
        return 1


if __name__ == "__main__":
    sys.exit(main())
