// 전역 상태
let currentRound = 1;
let direction = 'ko_to_en';
let autoSpeak = false;
let quizInProgress = false;
let currentEnglishWord = '';

// DOM 요소
const elements = {
    roundDisplay: document.getElementById('round-display'),
    directionBtn: document.getElementById('direction-btn'),
    startBtn: document.getElementById('start-btn'),
    nextRoundBtn: document.getElementById('next-round-btn'),
    wrongRetestBtn: document.getElementById('wrong-retest-btn'),
    printBtn: document.getElementById('print-btn'),
    resetBtn: document.getElementById('reset-btn'),
    quizStatus: document.getElementById('quiz-status'),
    question: document.getElementById('question'),
    answerInput: document.getElementById('answer-input'),
    submitBtn: document.getElementById('submit-btn'),
    speakBtn: document.getElementById('speak-btn'),
    autoSpeakCheck: document.getElementById('auto-speak-check'),
    skipBtn: document.getElementById('skip-btn'),
    revealBtn: document.getElementById('reveal-btn'),
    resultsSection: document.getElementById('results-section'),
    scoreDisplay: document.getElementById('score-display'),
    resultsList: document.getElementById('results-list'),
    retakeBtn: document.getElementById('retake-btn'),
    printSection: document.getElementById('print-section'),
    printContent: document.getElementById('print-content'),
    closePrintBtn: document.getElementById('close-print-btn')
};

// 유틸리티: Toast 메시지 표시
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.remove();
    }, 3000);
}

// 유틸리티: API 호출
async function apiCall(endpoint, method = 'GET', data = null) {
    try {
        const options = {
            method: method,
            headers: {
                'Content-Type': 'application/json',
            }
        };
        
        if (data) {
            options.body = JSON.stringify(data);
        }
        
        const response = await fetch(endpoint, options);
        const result = await response.json();
        
        return result;
    } catch (error) {
        console.error('API Error:', error);
        showToast('서버 오류가 발생했습니다.', 'error');
        return { success: false, message: error.message };
    }
}

// 초기화
async function init() {
    const result = await apiCall('/api/init');
    if (result.success) {
        currentRound = result.current_round;
        direction = result.direction;
        updateRoundDisplay();
        updateDirectionButton();
    }
    
    // 결과 섹션 숨김
    elements.resultsSection.style.display = 'none';
    
    attachEventListeners();
}

// 차수 표시 업데이트
function updateRoundDisplay() {
    elements.roundDisplay.textContent = `현재 차수: ${currentRound}차`;
}

// 방향 버튼 업데이트
function updateDirectionButton() {
    elements.directionBtn.textContent = direction === 'ko_to_en' ? '한글 → 영어' : '영어 → 한글';
}

// 이벤트 리스너 연결
function attachEventListeners() {
    elements.directionBtn.addEventListener('click', toggleDirection);
    elements.startBtn.addEventListener('click', startQuiz);
    elements.nextRoundBtn.addEventListener('click', nextRound);
    elements.wrongRetestBtn.addEventListener('click', retakeWrong);
    elements.printBtn.addEventListener('click', printWords);
    elements.resetBtn.addEventListener('click', resetAll);
    elements.submitBtn.addEventListener('click', submitAnswer);
    elements.answerInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            submitAnswer();
        }
    });
    elements.speakBtn.addEventListener('click', speak);
    elements.autoSpeakCheck.addEventListener('change', (e) => {
        autoSpeak = e.target.checked;
    });
    elements.skipBtn.addEventListener('click', skip);
    elements.revealBtn.addEventListener('click', reveal);
    elements.retakeBtn.addEventListener('click', startQuiz);
    elements.closePrintBtn.addEventListener('click', () => {
        elements.printSection.style.display = 'none';
    });
}

// 방향 토글
async function toggleDirection() {
    const result = await apiCall('/api/toggle_direction', 'POST');
    if (result.success) {
        direction = result.direction;
        updateDirectionButton();
    }
}

// 시험 시작
async function startQuiz() {
    const result = await apiCall('/api/start_quiz', 'POST', { direction });
    
    if (!result.success) {
        showToast(result.message, 'error');
        return;
    }
    
    if (result.message) {
        showToast(result.message, 'warning');
    }
    
    quizInProgress = true;
    elements.resultsSection.style.display = 'none';
    elements.nextRoundBtn.disabled = true;
    elements.wrongRetestBtn.disabled = true;
    
    showToast('시험을 시작합니다!', 'success');
    await loadQuestion();
}

// 문제 불러오기
async function loadQuestion() {
    const result = await apiCall('/api/get_question');
    
    if (!result.success) {
        if (result.finished) {
            await showResults();
        }
        return;
    }
    
    elements.question.textContent = `${result.question_number}. ${result.question}`;
    elements.quizStatus.textContent = `문항 진행: ${result.question_number}/${result.total_questions} | 남은: ${result.remaining}`;
    elements.answerInput.value = '';
    elements.answerInput.focus();
    
    currentEnglishWord = result.english;
    
    // 자동 발음
    if (autoSpeak) {
        speak();
    }
}

// 답안 제출
async function submitAnswer() {
    const answer = elements.answerInput.value.trim();
    
    if (!answer) {
        showToast('답을 입력하세요.', 'warning');
        return;
    }
    
    const result = await apiCall('/api/submit_answer', 'POST', { answer });
    
    if (!result.success) {
        showToast(result.message, 'error');
        return;
    }
    
    if (result.is_correct) {
        showToast('정답입니다! ✓', 'success');
    } else {
        showToast(`오답입니다. 정답: ${result.correct_answer}`, 'error');
    }
    
    await loadQuestion();
}

// 건너뛰기
async function skip() {
    const result = await apiCall('/api/skip', 'POST');
    
    if (result.success) {
        showToast('건너뛰기 (오답 처리)', 'warning');
        await loadQuestion();
    }
}

// 정답 보기
async function reveal() {
    const result = await apiCall('/api/reveal', 'POST');
    
    if (result.success) {
        showToast(`정답: ${result.answer}`, 'warning');
        await loadQuestion();
    }
}

// 결과 표시
async function showResults() {
    quizInProgress = false;
    const result = await apiCall('/api/get_results');
    
    if (!result.success) {
        showToast(result.message, 'error');
        return;
    }
    
    elements.question.textContent = '시험 종료';
    elements.quizStatus.textContent = `채점 완료: ${result.score} / ${result.total} 정답`;
    
    // 점수 표시
    elements.scoreDisplay.innerHTML = `
        <div>점수: ${result.score} / ${result.total} (${result.percentage}%)</div>
    `;
    
    // 결과 리스트
    elements.resultsList.innerHTML = result.results.map(item => {
        const className = item.is_correct ? 'correct' : 'wrong';
        const mark = item.is_correct ? 'O' : 'X';
        const markClass = item.is_correct ? 'correct' : 'wrong';
        
        return `
            <div class="result-item ${className}">
                <span class="result-mark ${markClass}">[${mark}]</span>
                <strong>질문:</strong> ${item.question} |
                <strong>정답:</strong> ${item.correct_answer} |
                <strong>입력:</strong> ${item.user_answer || '(공백)'}
            </div>
        `;
    }).join('');
    
    elements.resultsSection.style.display = 'block';
    elements.wrongRetestBtn.disabled = false;
    
    showToast('시험이 완료되었습니다!', 'success');
}

// 오답 재시험
async function retakeWrong() {
    const result = await apiCall('/api/retake_wrong', 'POST');
    
    if (!result.success) {
        showToast(result.message, 'warning');
        elements.nextRoundBtn.disabled = false;
        elements.wrongRetestBtn.disabled = true;
        return;
    }
    
    quizInProgress = true;
    elements.resultsSection.style.display = 'none';
    showToast(`오답 ${result.total_questions}개로 재시험을 시작합니다.`, 'success');
    
    await loadQuestion();
}

// 다음 차수
async function nextRound() {
    const result = await apiCall('/api/next_round', 'POST');
    
    if (result.success) {
        currentRound = result.new_round;
        updateRoundDisplay();
        elements.nextRoundBtn.disabled = true;
        elements.wrongRetestBtn.disabled = true;
        showToast(`${currentRound}차로 이동했습니다.`, 'success');
    }
}

// 전체 초기화
async function resetAll() {
    if (!confirm('정말 초기화하시겠습니까?\n(오답이력, 차수 진행 상태가 모두 삭제됩니다)')) {
        return;
    }
    
    const confirmText = prompt('초기화 라고 입력하세요');
    if (confirmText !== '초기화') {
        showToast('입력 불일치로 초기화를 취소했습니다.', 'warning');
        return;
    }
    
    const result = await apiCall('/api/reset_all', 'POST');
    
    if (result.success) {
        showToast(result.message, 'success');
        currentRound = 1;
        updateRoundDisplay();
        elements.resultsSection.style.display = 'none';
        elements.nextRoundBtn.disabled = true;
        elements.wrongRetestBtn.disabled = true;
    } else {
        showToast(result.message, 'error');
    }
}

// 단어장 출력
async function printWords() {
    const result = await apiCall('/api/get_word_list');
    
    if (!result.success || result.words.length === 0) {
        showToast('출력할 단어가 없습니다.', 'warning');
        return;
    }
    
    // 2단으로 나누기
    const mid = Math.ceil(result.words.length / 2);
    const leftWords = result.words.slice(0, mid);
    const rightWords = result.words.slice(mid);
    
    const leftTable = `
        <table border="1" cellpadding="6" cellspacing="0" style="width: 48%; border-collapse: collapse;">
            <tr style="background-color: #FFE5B4;">
                <th style="width: 10%;">#</th>
                <th style="width: 30%;">영어</th>
                <th style="width: 30%;">발음</th>
                <th style="width: 30%;">한글</th>
            </tr>
            ${leftWords.map(w => `
                <tr>
                    <td style="text-align: center;">${w.number}</td>
                    <td><strong style="color: #0066CC;">${w.english}</strong>${w.error_count > 0 ? ` ❌${w.error_count}` : ''}</td>
                    <td style="color: #666;">${w.ipa || ''}</td>
                    <td>${w.korean}</td>
                </tr>
            `).join('')}
        </table>
    `;
    
    const rightTable = `
        <table border="1" cellpadding="6" cellspacing="0" style="width: 48%; border-collapse: collapse;">
            <tr style="background-color: #FFE5B4;">
                <th style="width: 10%;">#</th>
                <th style="width: 30%;">영어</th>
                <th style="width: 30%;">발음</th>
                <th style="width: 30%;">한글</th>
            </tr>
            ${rightWords.map(w => `
                <tr>
                    <td style="text-align: center;">${w.number}</td>
                    <td><strong style="color: #0066CC;">${w.english}</strong>${w.error_count > 0 ? ` ❌${w.error_count}` : ''}</td>
                    <td style="color: #666;">${w.ipa || ''}</td>
                    <td>${w.korean}</td>
                </tr>
            `).join('')}
        </table>
    `;
    
    elements.printContent.innerHTML = `
        <button onclick="window.print()" style="padding: 10px 20px; margin-bottom: 10px; font-size: 14px; background-color: #B8E6B8; border: none; border-radius: 5px; cursor: pointer;">🖨️ 인쇄하기</button>
        <h2 style="text-align: center; color: #0066CC;">📚 ${result.round}차 단어장 - 총 ${result.total}개</h2>
        <p style="text-align: center; color: #666;">❌ = 이전에 틀린 횟수</p>
        <div class="print-content" style="display: flex; gap: 15px; justify-content: space-between;">
            ${leftTable}
            ${rightTable}
        </div>
    `;
    
    elements.printSection.style.display = 'block';
}

// TTS 발음 (Web Speech API)
function speak() {
    if (!currentEnglishWord) {
        showToast('발음할 단어가 없습니다.', 'warning');
        return;
    }
    
    // Web Speech API 지원 확인
    if (!('speechSynthesis' in window)) {
        showToast('이 브라우저는 음성 합성을 지원하지 않습니다.', 'error');
        return;
    }
    
    // 기존 발음 중지
    window.speechSynthesis.cancel();
    
    const utterance = new SpeechSynthesisUtterance(currentEnglishWord);
    utterance.lang = 'en-US';
    utterance.rate = 0.9; // 약간 느리게
    utterance.pitch = 1.0;
    utterance.volume = 1.0;
    
    // 영어 음성 찾기
    const voices = window.speechSynthesis.getVoices();
    const enVoice = voices.find(voice => voice.lang.startsWith('en-'));
    if (enVoice) {
        utterance.voice = enVoice;
    }
    
    window.speechSynthesis.speak(utterance);
}

// 음성 로드 (일부 브라우저에서 필요)
if ('speechSynthesis' in window) {
    window.speechSynthesis.onvoiceschanged = () => {
        window.speechSynthesis.getVoices();
    };
}

// 페이지 로드 시 초기화
document.addEventListener('DOMContentLoaded', init);



