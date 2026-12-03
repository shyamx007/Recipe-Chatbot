import React, { memo, useEffect, useState } from "react";

const CUISINE_FALLBACK = {
  "south indian": "/images/dishes/dosa.svg",
  "north indian": "/images/dishes/paneer_curry.svg",
  chinese: "/images/dishes/noodles.svg",
  italian: "/images/dishes/pasta.svg",
  continental: "/images/dishes/breakfast.svg",
  mexican: "/images/dishes/tacos.svg",
};

/**
 * Responsive, lazy-loaded recipe image with fixed-aspect container,
 * calm shimmer placeholder while loading, and graceful fallback on error.
 */
export const RecipeImage = memo(function RecipeImage({
  src,
  alt,
  cuisine = "",
  className = "",
  eager = false,
}) {
  const fallback =
    CUISINE_FALLBACK[(cuisine || "").toLowerCase()] || "/images/dishes/biryani.svg";

  const [currentSrc, setCurrentSrc] = useState(src || fallback);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    setCurrentSrc(src || fallback);
    setLoaded(false);
  }, [src, fallback]);

  return (
    <div className={`recipe-img-frame ${loaded ? "is-loaded" : "is-loading"} ${className}`}>
      {!loaded && <div className="img-shimmer" aria-hidden="true" />}
      <img
        src={currentSrc}
        alt={alt}
        loading={eager ? "eager" : "lazy"}
        decoding="async"
        onLoad={() => setLoaded(true)}
        onError={() => {
          if (currentSrc !== fallback) {
            setCurrentSrc(fallback);
          } else {
            setLoaded(true);
          }
        }}
      />
    </div>
  );
});
