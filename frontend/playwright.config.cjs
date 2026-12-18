module.exports = {
  timeout: 90000,
  use: {
    channel: process.env.CI ? undefined : "chrome",
    viewport: { width: 1440, height: 900 },
    reducedMotion: "reduce",
  },
};
