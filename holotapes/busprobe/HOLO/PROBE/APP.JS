(function () {
  // Bus probe: find which board pads carry I2C bus 2 (B10 = SCL, B11 = SDA).
  // Each wheel press moves to the next phase and beeps that many times, so it
  // can be used with the screen face-down:
  //   1 beep  - SCL switches between 0 V and 3.3 V every 3 seconds
  //   2 beeps - SDA does the same
  //   3 beeps - idle, bus handed back to the FM tuner
  // Pins are only ever driven open-drain, so nothing fights the tuner.
  // Leaving the app, or 15 minutes passing, always restores the bus.
  var phase = 0, lvl = 1, timer, auto, awake;
  var names = ["IDLE - PRESS WHEEL TO START", "PHASE 1: B10 (SCL) SWITCHING", "PHASE 2: B11 (SDA) SWITCHING"];

  function release() {
    if (timer) { clearInterval(timer); timer = undefined; }
    try { Pip.I2CInit(I2C2); } catch (e) {}
  }
  function beep(n) {
    for (var i = 0; i < n; i++) setTimeout(function () { Pip.playSound("TAB"); }, i * 350);
  }
  function draw() {
    h.reset().clear().setColor(3).setFont("Monofonto28").setFontAlign(0, -1).drawString("BUS PROBE", 240, 30);
    h.setFont("Monofonto18").drawString(names[phase], 240, 110);
    if (phase) h.setFont("Monofonto36").drawString(lvl ? "HIGH  3.3 V" : "LOW  0 V", 240, 160);
    h.setFont("Monofonto14").setColor(1).drawString("PRESS WHEEL: NEXT PHASE    MODE BUTTON: EXIT", 240, 284);
  }
  function start(pin) {
    release();
    pinMode(pin, "opendrain");
    lvl = 1; pin.write(1);
    timer = setInterval(function () { lvl = lvl ? 0 : 1; pin.write(lvl); draw(); }, 3000);
  }
  function onKnob(d) {
    if (d) return;
    phase = (phase + 1) % 3;
    global.PROBE_STATE = { phase: phase, presses: (global.PROBE_STATE ? PROBE_STATE.presses : 0) + 1 };
    if (phase == 1) start(EXT_SCL); else if (phase == 2) start(EXT_SDA); else release();
    beep(phase || 3);
    draw();
  }

  awake = setInterval(function () { Pip.kickIdleTimer(); }, 60000);
  auto = setTimeout(function () { phase = 0; release(); beep(3); draw(); }, 15 * 60000);
  draw();
  Pip.on("knob1", onKnob);

  return {
    id: "PROBE",
    notDefault: true,
    fullscreen: true,
    remove: function () {
      clearTimeout(auto); clearInterval(awake);
      Pip.removeListener("knob1", onKnob);
      delete global.PROBE_STATE;
      release();
    }
  };
})
