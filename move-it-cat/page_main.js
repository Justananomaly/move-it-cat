/* Move it, Cat! four SPACE CAT pages, one fixed design each (no controls, nothing follows the music) */
function mcPage(now, v, i) { MC_SCENES[Math.max(0, Math.min(3, (i || 1) - 1))](now, v); }
(function () {
    var names = ["Zero-G", "Sunset Grid", "Mixtape", "Warp Speed"];
    for (var i = 0; i < 4; i++) (function (n) {
        fsRegisterPage("mcat" + n, function (now, v) { mcPage(now, v, n); }, "mc_screen" + n, "move-it-cat", ["kit"], "kit", "style", names[n - 1]);
    })(i + 1);
})();
