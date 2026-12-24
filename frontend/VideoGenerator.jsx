import { useState, useEffect, useRef } from "react";

const API_URL = "http://localhost:8000";
const API_KEY = "dev-secret-key";

export default function VideoGenerator() {
  const [prompt, setPrompt] = useState("");
  const [duration, setDuration] = useState(5);
  const [aspectRatio, setAspectRatio] = useState("9:16");
  const [job, setJob] = useState(null);
  const [error, setError] = useState("");
  const timerRef = useRef(null);

  useEffect(() => () => clearInterval(timerRef.current), []);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setJob(null);
    clearInterval(timerRef.current);

    const res = await fetch(`${API_URL}/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-API-Key": API_KEY },
      body: JSON.stringify({ prompt, duration, aspect_ratio: aspectRatio, provider: "mock" }),
    });
    const data = await res.json();
    if (!res.ok) {
      setError(data.detail || "Erreur lors de la création du job.");
      return;
    }

    setJob({ job_id: data.job_id, status: "queued" });
    timerRef.current = setInterval(async () => {
      const check = await fetch(`${API_URL}/jobs/${data.job_id}`);
      const statusData = await check.json();
      setJob(statusData);
      if (["completed", "failed"].includes(statusData.status)) {
        clearInterval(timerRef.current);
      }
    }, 2000);
  }

  return (
    <div style={{ maxWidth: 520, margin: "2rem auto", fontFamily: "sans-serif" }}>
      <h2>Générateur Vidéo IA</h2>
      <form onSubmit={handleSubmit} style={{ display: "grid", gap: 12 }}>
        <textarea
          rows={3}
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Décris la scène à générer..."
          required
        />
        <div style={{ display: "flex", gap: 12 }}>
          <label>
            Durée (s) :
            <input type="number" min={3} max={10} value={duration} onChange={(e) => setDuration(Number(e.target.value))} />
          </label>
          <label>
            Format :
            <select value={aspectRatio} onChange={(e) => setAspectRatio(e.target.value)}>
              <option value="9:16">9:16 (Shorts)</option>
              <option value="16:9">16:9 (Paysage)</option>
            </select>
          </label>
        </div>
        <button type="submit">Générer</button>
      </form>

      {error && <p style={{ color: "crimson" }}>{error}</p>}
      {job && (
        <div style={{ marginTop: 20 }}>
          <p><strong>Statut :</strong> {job.status}</p>
          {job.error && <p style={{ color: "crimson" }}>{job.error}</p>}
          {job.video_url && (
            <div>
              <video src={`${API_URL}${job.video_url}`} controls width="100%" />
              <a href={`${API_URL}${job.video_url}`} download>Télécharger le MP4</a>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
