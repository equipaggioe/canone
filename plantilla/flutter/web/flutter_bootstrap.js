{{flutter_js}}
{{flutter_build_config}}

// flutter.md, «Entrega»: the fallback fonts come from the PWA itself,
// where scripts/pwa.py copies them, and not from fonts.gstatic.com.
_flutter.loader.load({
  config: {
    fontFallbackBaseUrl: "fonts/",
  },
});
