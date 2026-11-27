const quizContainer = document.getElementById("quizContainer");
const submitQuizBtn = document.getElementById("submitQuizBtn");
const backToResultBtn = document.getElementById("backToResultBtn");
const scoreBox = document.getElementById("scoreBox");

let quizData = null;

function tryParseQuizData(raw) {
  try {
    const parsed = JSON.parse(raw);

    // กรณี backend return { quiz: "json string" }
    if (parsed.quiz && typeof parsed.quiz === "string") {
      return JSON.parse(parsed.quiz);
    }

    // กรณี backend return { questions: [...] } ตรง ๆ
    return parsed;
  } catch (error) {
    return null;
  }
}

function renderQuiz(data) {
  const questions = data?.questions || [];

  if (!questions.length) {
    quizContainer.innerHTML = `
      <div class="summary-box">
        ไม่พบข้อมูลคำถาม หรือ AI ยังไม่ได้ส่ง JSON ที่ถูกต้องกลับมา
      </div>
    `;
    submitQuizBtn.style.display = "none";
    return;
  }

  quizContainer.innerHTML = "";

  const escapeHtml = (str) => {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  };

  questions.forEach((item, index) => {
    const block = document.createElement("div");
    block.className = "quiz-card";

    const choicesHtml = item.choices.map((choice, choiceIndex) => {
      const choiceId = `q${index}_choice${choiceIndex}`;
      const safeChoice = escapeHtml(choice);
      return `
        <label class="choice-item" for="${choiceId}">
          <input type="radio" id="${choiceId}" name="question_${index}" value="${safeChoice}">
          <span>${safeChoice}</span>
        </label>
      `;
    }).join("");

    block.innerHTML = `
      <div class="quiz-question">
        <strong>ข้อ ${index + 1}:</strong> ${item.question}
      </div>
      <div class="quiz-choices">
        ${choicesHtml}
      </div>
      <div class="answer-result" id="answerResult_${index}" style="display:none;"></div>
    `;

    // Clear previous highlights when user selects another option
    const radios = block.querySelectorAll('input[type="radio"]');
    radios.forEach(radio => {
      radio.addEventListener('change', () => {
        const labels = block.querySelectorAll('.choice-item');
        labels.forEach(l => l.classList.remove('selected'));
        radio.closest('.choice-item').classList.add('selected');
      });
    });

    quizContainer.appendChild(block);
  });
}

function gradeQuiz() {
  const questions = quizData?.questions || [];
  let score = 0;

  questions.forEach((item, index) => {
    const selected = document.querySelector(`input[name="question_${index}"]:checked`);
    const resultBox = document.getElementById(`answerResult_${index}`);
    const labels = document.querySelectorAll(`input[name="question_${index}"]`);

    if (!resultBox) return;

    resultBox.style.display = "block";

    // Helper to normalize strings: remove ALL spaces, convert to lowercase
    const normalizeString = (str) => {
      if (str === null || str === undefined) return "";
      return String(str).replace(/\s+/g, '').toLowerCase();
    };

    const isMatch = (val1, val2) => {
      const n1 = normalizeString(val1);
      const n2 = normalizeString(val2);
      if (n1 === n2) return true;
      
      // Remove leading prefix like 'ก.', 'A.', '1)', 'ข้อ 1' and compare again
      const stripPrefix = (s) => s.replace(/^[ก-ฮa-z0-9][\.\)]/, '').replace(/^ข้อ[0-9]+/, '');
      if (stripPrefix(n1) === stripPrefix(n2)) return true;

      return false; // Avoid includes() to prevent "1" matching "10" bug
    };

    const correctAnswerStr = String(item.answer);

    // Revert all choice-item colors and highlight the correct one
    labels.forEach(radio => {
      radio.closest('.choice-item').classList.remove('correct-choice', 'incorrect-choice');
      
      if (isMatch(radio.value, item.answer)) {
         radio.closest('.choice-item').classList.add('correct-choice-highlight');
      }
    });

    if (selected) {
      const isCorrect = isMatch(selected.value, item.answer);

      if (isCorrect) {
        score++;
        selected.closest('.choice-item').classList.add('correct-choice');
        resultBox.className = "answer-result correct";
        withIcon(resultBox, 'check', 'ถูกต้อง');
      } else {
        selected.closest('.choice-item').classList.add('incorrect-choice');
        resultBox.className = "answer-result incorrect";
        withIcon(resultBox, 'x', `ผิด คำตอบที่ถูกคือ: ${correctAnswerStr}`);
      }
    } else {
      resultBox.className = "answer-result incorrect";
      resultBox.textContent = `ยังไม่ได้เลือกคำตอบ | คำตอบที่ถูกคือ: ${correctAnswerStr}`;
    }
  });

  // scoreBox.style.display = "block";
  // scoreBox.textContent = `คะแนนของคุณ: ${score} / ${questions.length}`;

  showScoreModal(score, questions.length);
}

// text goes in via append() so AI-generated strings are never parsed as HTML
function withIcon(el, name, text) {
  el.innerHTML = `<svg class="i" width="1.2em" height="1.2em"><use href="static/icons.svg?v=2#${name}"/></svg> `;
  el.append(text);
}

function showScoreModal(score, total) {
  const modal = document.getElementById("scoreModalOverlay");
  const scoreText = document.getElementById("modalScoreText");
  const feedbackText = document.getElementById("modalFeedbackText");
  
  scoreText.textContent = `${score}/${total}`;
  
  const percentage = (score / total) * 100;
  if (percentage === 100) {
    withIcon(feedbackText, "trophy", "เก่งมาก! ถูกหมดเลย");
  } else if (percentage >= 70) {
    withIcon(feedbackText, "thumbs-up", "ทำได้ดีมากครับ!");
  } else if (percentage >= 50) {
    withIcon(feedbackText, "star", "ผ่านเกณฑ์! พยายามอีกนิดนะ");
  } else {
    withIcon(feedbackText, "flame", "ไม่เป็นไรนะ ลองทบทวนเนื้อหาแล้วทำใหม่ดู!");
  }

  modal.style.display = "flex";
  window.scrollTo({
    top: document.body.scrollHeight,
    behavior: "smooth"
  });
}

document.getElementById("tryAgainBtn")?.addEventListener("click", () => {
  document.getElementById("scoreModalOverlay").style.display = "none";
  // ล้างการสไตล์และ choice ที่เลือกไว้ทั้งหมด
  renderQuiz(quizData);
  window.scrollTo({ top: 0, behavior: "smooth" });
});

document.getElementById("newQuizBtn")?.addEventListener("click", () => {
  window.location.href = "/result";
});

document.getElementById("retryBtn")?.addEventListener("click", () => {
  window.location.href = "/result";
});

const topBackBtn = document.getElementById("topBackBtn");
if (topBackBtn) {
  topBackBtn.addEventListener("click", function () {
    window.location.href = "/result";
  });
}

const viewAnswersBtn = document.getElementById("viewAnswersBtn");
if (viewAnswersBtn) {
  viewAnswersBtn.addEventListener("click", function () {
    document.getElementById("scoreModalOverlay").style.display = "none";
  });
}

(function initQuizPage() {
  const rawQuizData = localStorage.getItem("quizData");

  console.log("========== QUIZ DEBUG ==========");
  console.log("RAW quizData from localStorage:");
  console.log(rawQuizData);

  if (!rawQuizData) {
    quizContainer.innerHTML = "";
    document.getElementById("errorCard").style.display = "block";
    submitQuizBtn.style.display = "none";
    return;
  }

  quizData = tryParseQuizData(rawQuizData);

  console.log("PARSED quizData object:");
  console.log(quizData);

  if (quizData?.questions) {
    console.table(quizData.questions);
  }

  if (!quizData) {
    quizContainer.innerHTML = "";
    document.getElementById("errorCard").style.display = "block";
    submitQuizBtn.style.display = "none";
    return;
  }

  renderQuiz(quizData);
  console.log("RAW quizData from localStorage:");
console.log(rawQuizData);

// อันนี้สำคัญ
try {
  const parsedRaw = JSON.parse(rawQuizData);

  if (parsedRaw.raw_text) {
    console.log("===== AI RAW TEXT START =====");
    console.log(parsedRaw.raw_text);
    console.log("===== AI RAW TEXT END =====");
  }
} catch(e) {
  console.log("localStorage JSON parse error");
}
})();

submitQuizBtn.addEventListener("click", gradeQuiz);

backToResultBtn.addEventListener("click", function () {
  window.location.href = "/result";
});