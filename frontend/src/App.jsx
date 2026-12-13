import { useEffect, useState } from "react";
import axios from "axios";
import {
  HeartHandshake,
  ShieldCheck,
  Languages,
  ArrowRight,
  ArrowLeft,
  CheckCircle,
  AlertCircle,
  LoaderCircle,
  Phone,
  Users,
  BookOpen,
} from "lucide-react";
import "./App.css";

const API = "http://127.0.0.1:8000/api/v1";

function App() {
  const [language, setLanguage] = useState("en");
  const [page, setPage] = useState("home");
  const [questions, setQuestions] = useState([]);
  const [responses, setResponses] = useState({});
  const [followUps, setFollowUps] = useState([]);
  const [followUpAnswers, setFollowUpAnswers] = useState({});
  const [reflection, setReflection] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const isHindi = language === "hi";

  const t = {
    title: isHindi ? "सहारा" : "Sahaara",
    subtitle: isHindi
      ? "एक सुरक्षित और सहायक अनुभव"
      : "A supportive space to pause, reflect and find support",
    start: isHindi ? "शुरू करें" : "Get Started",
    home: isHindi ? "होम" : "Home",
    assessment: isHindi ? "वेलबीइंग चेक-इन" : "Wellbeing Check-in",
    support: isHindi ? "सहायता" : "Support",
    back: isHindi ? "वापस" : "Back",
    next: isHindi ? "आगे बढ़ें" : "Continue",
    submit: isHindi ? "जवाब जमा करें" : "Submit Responses",
    reflection: isHindi
      ? "क्या आप कुछ और साझा करना चाहते हैं? (वैकल्पिक)"
      : "Would you like to share anything else? (Optional)",
    warning: isHindi
      ? "यह केवल काल्पनिक डेटा के लिए अकादमिक डेमो है। अपनी वास्तविक निजी या आघात संबंधी जानकारी दर्ज न करें।"
      : "Academic demonstration using synthetic examples only. Do not enter real personal or trauma-related information.",
  };

  useEffect(() => {
    axios
      .get("http://127.0.0.1:8000/health")
      .catch(() => setError("Backend is not connected. Start the FastAPI server."));
  }, []);

  async function startAssessment() {
    setLoading(true);
    setError("");

    try {
      const response = await axios.get(
        `${API}/assessments/questionnaire?language=${language}`
      );

      setQuestions(response.data.questions || []);
      setResponses({});
      setFollowUps([]);
      setFollowUpAnswers({});
      setReflection("");
      setResult(null);
      setPage("assessment");
    } catch (err) {
      setError(
        "Unable to load questionnaire. Please check whether the backend is running."
      );
    } finally {
      setLoading(false);
    }
  }

  function updateResponse(id, value) {
    setResponses((previous) => ({
      ...previous,
      [id]: value,
    }));
  }

  async function loadFollowUps() {
    setLoading(true);
    setError("");

    try {
      const payload = {
        consent_to_process: true,
        language,
        responses,
        follow_up_answers: {},
        reflection: reflection || null,
      };

      const response = await axios.post(
        `${API}/assessments/questionnaire/follow-ups`,
        payload
      );

      setFollowUps(response.data.follow_up_questions || []);
      setPage("followups");
    } catch (err) {
      setError("Unable to process responses. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  async function submitAssessment() {
    setLoading(true);
    setError("");

    try {
      const payload = {
        consent_to_process: true,
        language,
        responses,
        follow_up_answers: followUpAnswers,
        reflection: reflection || null,
      };

      const response = await axios.post(
        `${API}/assessments/questionnaire/assess`,
        payload
      );

      setResult(response.data);
      setPage("results");
    } catch (err) {
      setError("Assessment could not be completed. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <header className="navbar">
        <div className="brand">
          <div className="brand-icon">
            <HeartHandshake size={25} />
          </div>
          <span>{t.title}</span>
        </div>

        <nav>
          <button onClick={() => setPage("home")}>{t.home}</button>
          <button onClick={() => setPage("support")}>{t.support}</button>

          <button
            className="language-button"
            onClick={() => setLanguage(language === "en" ? "hi" : "en")}
          >
            <Languages size={17} />
            {isHindi ? "English" : "हिन्दी"}
          </button>
        </nav>
      </header>

      {error && (
        <div className="error-banner">
          <AlertCircle size={18} />
          {error}
          <button onClick={() => setError("")}>×</button>
        </div>
      )}

      <main>
        {page === "home" && (
          <section className="hero">
            <div className="hero-content">
              <div className="eyebrow">
                <ShieldCheck size={16} />
                {isHindi ? "सुरक्षित सहायता स्थान" : "A SUPPORTIVE SPACE"}
              </div>

              <h1>
                {isHindi
                  ? "आपकी भावनाएं महत्वपूर्ण हैं।"
                  : "Your feelings matter."}
                <span>
                  {isHindi
                    ? " आपकी बात सुनी जानी चाहिए।"
                    : " Your voice deserves to be heard."}
                </span>
              </h1>

              <p>{t.subtitle}</p>

              <button
                className="primary-button"
                onClick={startAssessment}
                disabled={loading}
              >
                {loading ? (
                  <LoaderCircle className="spin" size={18} />
                ) : (
                  <>
                    {t.start} <ArrowRight size={18} />
                  </>
                )}
              </button>

              <div className="hero-note">
                <ShieldCheck size={17} />
                {isHindi
                  ? "गैर-नैदानिक अकादमिक प्रोटोटाइप"
                  : "Non-diagnostic academic prototype"}
              </div>
            </div>

            <div className="hero-card">
              <div className="illustration">
                <HeartHandshake size={85} strokeWidth={1.2} />
              </div>
              <h3>
                {isHindi ? "आप अकेले नहीं हैं" : "You are not alone"}
              </h3>
              <p>
                {isHindi
                  ? "एक छोटा कदम भी सहायता पाने की शुरुआत हो सकता है।"
                  : "Taking a small step towards support matters."}
              </p>
            </div>
          </section>
        )}

        {page === "assessment" && (
          <section className="form-section">
            <button className="back-button" onClick={() => setPage("home")}>
              <ArrowLeft size={17} /> {t.back}
            </button>

            <div className="section-heading">
              <span className="eyebrow">WELLBEING CHECK-IN</span>
              <h1>{t.assessment}</h1>
              <p>{t.warning}</p>
            </div>

            {questions.map((question, index) => (
              <div className="question-card" key={question.id}>
                <span className="question-number">QUESTION {index + 1}</span>
                <h3>{question.prompt}</h3>

                <div className="options">
                  {(question.options || []).map((option) => (
                    <button
                      key={option.value}
                      className={
                        responses[question.id] === option.value
                          ? "option selected"
                          : "option"
                      }
                      onClick={() =>
                        updateResponse(question.id, option.value)
                      }
                    >
                      {option.label}
                    </button>
                  ))}
                </div>
              </div>
            ))}

            <div className="question-card">
              <h3>{t.reflection}</h3>
              <textarea
                value={reflection}
                maxLength={500}
                onChange={(e) => setReflection(e.target.value)}
                placeholder={t.warning}
              />
              <small>{reflection.length}/500</small>
            </div>

            <button
              className="primary-button"
              disabled={
                loading || Object.keys(responses).length !== questions.length
              }
              onClick={loadFollowUps}
            >
              {loading ? "Processing..." : t.next}
              <ArrowRight size={18} />
            </button>
          </section>
        )}

        {page === "followups" && (
          <section className="form-section">
            <button
              className="back-button"
              onClick={() => setPage("assessment")}
            >
              <ArrowLeft size={17} /> {t.back}
            </button>

            <div className="section-heading">
              <span className="eyebrow">OPTIONAL QUESTIONS</span>
              <h1>
                {isHindi ? "कुछ और सवाल" : "A little more about your needs"}
              </h1>
              <p>
                {isHindi
                  ? "ये सवाल वैकल्पिक हैं।"
                  : "These optional questions help identify support preferences."}
              </p>
            </div>

            {followUps.length === 0 && (
              <div className="question-card">
                <p>
                  {isHindi
                    ? "अभी कोई अतिरिक्त सवाल उपलब्ध नहीं है।"
                    : "No additional questions are needed."}
                </p>
              </div>
            )}

            {followUps.map((question) => (
              <div className="question-card" key={question.id}>
                <h3>{question.prompt}</h3>
                <div className="options">
                  {(question.options || []).map((option) => (
                    <button
                      key={option.value}
                      className={
                        followUpAnswers[question.id] === option.value
                          ? "option selected"
                          : "option"
                      }
                      onClick={() =>
                        setFollowUpAnswers((previous) => ({
                          ...previous,
                          [question.id]: option.value,
                        }))
                      }
                    >
                      {option.label}
                    </button>
                  ))}
                </div>
              </div>
            ))}

            <button
              className="primary-button"
              disabled={loading}
              onClick={submitAssessment}
            >
              {loading ? "Processing..." : t.submit}
              <ArrowRight size={18} />
            </button>
          </section>
        )}

        {page === "results" && result && (
          <section className="form-section results">
            <div className="result-icon">
              <CheckCircle size={38} />
            </div>

            <span className="eyebrow">YOUR CHECK-IN SUMMARY</span>
            <h1>
              {isHindi ? "आपके जवाब दर्ज हुए" : "Your responses have been reviewed"}
            </h1>

            <div className="result-card">
              <h3>
                {isHindi ? "जवाबों की पूर्णता" : "Response completeness"}
              </h3>
              <div className="progress">
                <div
                  style={{
                    width: `${result.response_completeness_percent || 0}%`,
                  }}
                />
              </div>
              <h2>{result.response_completeness_percent || 0}%</h2>
              <p>{result.completeness_notice}</p>
            </div>

            <h2>{isHindi ? "मुख्य अवलोकन" : "Observations"}</h2>

            {(result.observations || []).length === 0 ? (
              <p>
                {isHindi
                  ? "कोई विशेष अवलोकन उपलब्ध नहीं है।"
                  : "No specific observations were generated from these responses."}
              </p>
            ) : (
              result.observations.map((item, index) => (
                <div className="observation" key={index}>
                  <CheckCircle size={19} />
                  <p>{item.explanation}</p>
                </div>
              ))
            )}

            <div className="notice-card">
              <ShieldCheck size={22} />
              <div>
                <h3>Important notice</h3>
                <p>
                  This is not a clinical diagnosis, validated psychological
                  scale, or safety assessment. Human review and qualified
                  support are important.
                </p>
              </div>
            </div>

            <button className="primary-button" onClick={() => setPage("support")}>
              {t.support} <ArrowRight size={18} />
            </button>

            <button
              className="back-button"
              onClick={() => {
                setPage("home");
                setResult(null);
              }}
            >
              {t.home}
            </button>
          </section>
        )}

        {page === "support" && (
          <section className="support-section">
            <span className="eyebrow">SUPPORT & RESOURCES</span>
            <h1>{isHindi ? "सहायता के रास्ते" : "Finding the right support"}</h1>
            <p>
              {isHindi
                ? "जब आपको सहायता की आवश्यकता हो, तो किसी विश्वसनीय व्यक्ति या योग्य स्थानीय पेशेवर से संपर्क करें।"
                : "If you need support, consider reaching out to someone you trust or a qualified local professional."}
            </p>

            <div className="support-grid">
              <div className="support-card">
                <Users size={30} />
                <h3>Trusted Person</h3>
                <p>Talk with someone you feel comfortable with.</p>
              </div>

              <div className="support-card">
                <HeartHandshake size={30} />
                <h3>Professional Support</h3>
                <p>Consider speaking with a qualified counsellor.</p>
              </div>

              <div className="support-card">
                <BookOpen size={30} />
                <h3>Legal Assistance</h3>
                <p>Seek guidance from an appropriate legal aid service.</p>
              </div>

              <div className="support-card">
                <Phone size={30} />
                <h3>Immediate Help</h3>
                <p>
                  If you are in immediate danger, contact local emergency
                  services.
                </p>
              </div>
            </div>

            <button className="back-button" onClick={() => setPage("home")}>
              <ArrowLeft size={17} /> {t.home}
            </button>
          </section>
        )}
      </main>

      <footer>
        <div className="footer-brand">
          <HeartHandshake size={20} /> {t.title}
        </div>
        <p>
          Academic support prototype · Not a clinical diagnostic tool
        </p>
        <p>© 2026 Sahaara Project</p>
      </footer>
    </div>
  );
}

export default App;