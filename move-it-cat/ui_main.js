/* ---- Move it, Cat! screens ---- */
var MOD = {
    sceneKeys: ["kit"],
    scene: function (t, v, i) { mcPage(t, v, i); },
    kitName: "",
    init: function () { },
    excited: function () { return now() - ui.hitT < 160; },
    drumIndex: function () {                      /* the drum the DRUM page edits (the "Edit Pad" setting) as 0-16 */
        var d = DEF["pad"], i = d ? d.o.indexOf(gp("pad")) : 0;
        return i < 0 ? 0 : i;
    },
    poll: function () {
        var h = gp("ui_hit"), p = h.split(",");
        if (p.length === 2) {
            var cnt = parseInt(p[0], 10), v = parseInt(p[1], 10);
            if (ui.hitSeen >= 0 && cnt !== ui.hitSeen && v >= 0) {
                ui.hitT = now(); ui.hitV = v;
                if (ui.shift) {                   /* Shift + pad: jump to the DRUM page with that drum selected */
                    for (var i = 0; i < PAGES.length; i++) if (PAGES[i].drum) { ui.page = i; ui.focus = null; }
                    if (DEF["pad"] && DEF["pad"].o[v] !== undefined) sp("pad", DEF["pad"].o[v]);
                }
            }
            ui.hitSeen = cnt;
        }
        MOD.kitName = gp("kit").toUpperCase();
    },
    pageTitle: function (pg) {
        if (pg.drum) return "DRUM - " + gp("pad").toUpperCase();
        return { KIT: "MOVE IT, CAT!", SOUND: "SOUND", FX: "FX - VERB/VAPOR", BUS: "BUS-GLUE/PUMP" }[pg.t] || pg.t;
    },
    footer: function (pg) { return MOD.kitName; },
    jogClick: function () {                       /* click = audition: the selected drum on the DRUM page, else the last drum you hit */
        var pg = PAGES[ui.page];
        sp("audition", pg.drum ? MOD.drumIndex() : (ui.hitV >= 0 ? ui.hitV : 0));
    }
};
