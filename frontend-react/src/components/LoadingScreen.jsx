/* ================================================
   src/components/LoadingScreen.jsx
   Loading screen — dung khi check auth
   ================================================ */

export default function LoadingScreen() {
  return (
    <div className="loading-screen">
      <img
        src="/logo.svg"
        alt="PACS++"
        className="loading-screen__logo"
      />
      <span className="spinner" />
      <p className="loading-screen__text">
        Dang tai...
      </p>
    </div>
  )
}
