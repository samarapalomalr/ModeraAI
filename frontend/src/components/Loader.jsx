export default function Loader({
  title = "Analisando post com o Google Gemini...",
  subtitle = "Avaliando imagem, legenda e comentários. Isso pode levar alguns segundos.",
}) {
  return (
    <div className="card loader-card">
      <div className="spinner" />
      <p className="loader-highlight">{title}</p>
      {subtitle && <p className="subtitle">{subtitle}</p>}
    </div>
  );
}
