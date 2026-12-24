import { useState } from "react";

export function words(lang: string) {
  return (en: string, hi: string, mix: string) =>
    lang === "Hindi" ? hi : lang === "Hinglish" ? mix : en;
}
export function Contrast({ language = "English" }: { language?: string }) {
  const [high, set] = useState(
    document.documentElement.classList.contains("contrast"),
  );
  return (
    <button
      className="contrastBtn"
      aria-pressed={high}
      onClick={() => {
        document.documentElement.classList.toggle("contrast", !high);
        localStorage.setItem("contrast", String(!high));
        set(!high);
      }}
    >
      {words(language)("High contrast", "उच्च कंट्रास्ट", "High contrast mode")}
    </button>
  );
}
document.documentElement.classList.toggle(
  "contrast",
  localStorage.getItem("contrast") === "true",
);
