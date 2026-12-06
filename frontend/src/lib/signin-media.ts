const assets = import.meta.glob<string>([
  "../assets/signin/signin-hero.mp4",
  "../assets/signin/signin-hero-poster.jpg",
], { eager: true, query: "?url", import: "default" });

export const SIGNIN_MEDIA = {
  video: assets["../assets/signin/signin-hero.mp4"],
  poster: assets["../assets/signin/signin-hero-poster.jpg"],
};
