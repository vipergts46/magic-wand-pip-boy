(function (params) {
  // Hello-world holotape for the Pip-Boy 3000 (board SAPLING, Wand OS 1.2.0).
  // Contract: this file is eval'd by Pip.loadHolotape and must be a function
  // that returns { id, remove } - remove() is called when you leave the app.
  // Draw into `h` (480x320, 4 shades: colours 0-3); the OS flips it to the LCD.
  // Greets params.name if given, otherwise the character name set on the device.
  var name = "VAULT DWELLER";
  try { name = (params && params.name) || player.getinfo().name || name; } catch (e) {}
  var cols = [C.GREEN, C.AMBER, C.WHITE, C.BLUE];
  var colNames = ["GREEN", "AMBER", "WHITE", "BLUE"];
  var ci = NV ? 1 : 0, changed = false, timer;

  function pad(n) { return ("0" + n).substr(-2); }
  function row(y, k, v) {
    h.setFontAlign(-1, -1).setColor(2).drawString(k, 70, y);
    h.setColor(3).drawString(v, 230, y);
  }
  function draw() {
    try {
      var a = [0, 0, 0];
      try { a = Pip.accel.read(); } catch (e) {}
      var d = new Date(), m = process.memory();
      h.reset().clear();
      h.setColor(3).setFont("Monofonto36").setFontAlign(0, -1)
        .drawString("HELLO, " + name.toUpperCase(), 240, 22);
      h.fillRect(60, 68, 420, 69);
      h.setFont("Monofonto18");
      row(88, "TIME", pad(d.getHours()) + ":" + pad(d.getMinutes()) + ":" + pad(d.getSeconds()));
      row(116, "BATTERY", Pip.battLevel.toFixed(2) + " V" + (Pip.charging ? "  (CHARGING)" : ""));
      row(144, "CORE TEMP", E.getTemperature().toFixed(1) + " C");
      row(172, "TILT X/Y/Z", a.map(function (v) { return v.toFixed(2); }).join("  "));
      row(200, "FREE MEMORY", m.free + " / " + m.total + " VARS");
      row(228, "COLOUR", colNames[ci]);
      h.setFont("Monofonto14").setFontAlign(0, -1).setColor(1)
        .drawString("WHEEL: COLOUR    PRESS: BEEP    MODE BUTTON: EXIT", 240, 284);
    } catch (e) {
      clearInterval(timer); timer = undefined;
      print("HELLO draw error", e);
    }
  }
  function onKnob(d) {
    if (d) {
      ci = (ci + (d > 0 ? 1 : -1) + 4) % 4;
      changed = true;
      setRGB(cols[ci]);
      Pip.playSound("SCROLL");
    } else {
      Pip.playSound("TAB");
    }
    draw();
  }

  draw();
  timer = setInterval(draw, 1000);
  Pip.on("knob1", onKnob);

  return {
    id: "HELLO",
    notDefault: true,
    fullscreen: true,
    remove: function () {
      if (timer) clearInterval(timer);
      Pip.removeListener("knob1", onKnob);
      // put the stock colour back if we changed it
      if (changed) { try { setRGB(Pip.settings.theme || undefined); } catch (e) { setRGB(); } }
    }
  };
})
