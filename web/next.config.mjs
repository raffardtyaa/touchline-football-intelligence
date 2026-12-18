export default {
  devIndicators: false,
  poweredByHeader: false,
  async rewrites() {
    return [
      {
        source: "/v1/:path*",
        destination:
          (process.env.API_ORIGIN || "http://127.0.0.1:8765") + "/v1/:path*",
      },
    ];
  },
};
