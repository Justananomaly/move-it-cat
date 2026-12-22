/* ---- Move it, Cat! screens ---- */
var MOD = {
    sceneKeys: ["kit"],
    scene: function (t, v, i) { mcPage(t, v, i); },
    kitName: "",
    init: function () { },
    excited: function () { return now() - ui.hitT < 160; },
    poll: function () {
        var h = gp("ui_hit"), p = h.split(",");
        if (p.length === 2) {
            var cnt = parseInt(p[0], 10), v = parseInt(p[1], 10);
            if (ui.hitSeen >= 0 && cnt !== ui.hitSeen && v >= 0) {
                ui.hitT = now(); ui.hitV = v;
                if (ui.shift) { for (var i = 0; i < PAGES.length; i++) if (PAGES[i].v === v) ui.page = i; }
            }
            ui.hitSeen = cnt;
        }
        MOD.kitName = gp("kit").toUpperCase();
    },
    pageTitle: function (pg) {
        if (pg.v !== undefined) return "PAD " + (pg.v + 1) + " " + pg.t;
        /* fix: SOUND and PAD FX pages were titled "FX - VERB/VAPOR" */
        return { KIT: "MOVE IT, CAT!", SOUND: "SOUND", FX: "FX - VERB/VAPOR", BUS: "BUS-GLUE/PUMP", "PAD FX": "PAD TAPE / LO-FI" }[pg.t] || pg.t;
    },
    footer: function (pg) {
        if (pg.v !== undefined) return "CLICK=AUDITION";
        return MOD.kitName;
    },
    jogClick: function () {
        var pg = PAGES[ui.page];
        sp("audition", pg.v !== undefined ? pg.v : (ui.hitV >= 0 ? ui.hitV : 0));
    }
};
