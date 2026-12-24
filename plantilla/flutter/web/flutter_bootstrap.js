{{flutter_js}}
{{flutter_build_config}}

// flutter.md, «Web»: the fallback fonts come from the PWA itself, where
// scripts/pwa.py copies them, and not from fonts.gstatic.com. Without
// serviceWorkerSettings, the loader registers no service worker: the app
// registers its own, sw.js.
_flutter.loader.load({
  config: {
    fontFallbackBaseUrl: "fonts/",
  },
});
