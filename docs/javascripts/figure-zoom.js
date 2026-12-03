// Allow clicking any DUNE diagram to inspect it full-screen.
(function () {
  function attachZoomHandlers() {
    document.querySelectorAll("figure.dune-figure img").forEach((img) => {
      if (img.dataset.zoomBound === "1") return;
      img.dataset.zoomBound = "1";
      img.title = "Click to enlarge diagram";
      img.addEventListener("click", () => {
        const overlay = document.createElement("div");
        overlay.className = "dune-lightbox";
        const big = document.createElement("img");
        big.src = img.currentSrc || img.src;
        big.alt = img.alt || "Enlarged diagram";
        overlay.appendChild(big);

        const close = () => {
          overlay.remove();
          document.removeEventListener("keydown", onKey);
        };
        const onKey = (e) => {
          if (e.key === "Escape") close();
        };
        overlay.addEventListener("click", close);
        document.addEventListener("keydown", onKey);
        document.body.appendChild(overlay);
      });
    });
  }

  if (typeof document$ !== "undefined") {
    document$.subscribe(attachZoomHandlers);
  } else {
    document.addEventListener("DOMContentLoaded", attachZoomHandlers);
  }
})();
