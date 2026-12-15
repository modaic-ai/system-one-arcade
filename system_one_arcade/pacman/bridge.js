// Test hooks executed inside the external simulator's closure. Expose only
// screen pixels, score and episode termination to the evaluation process.
window.arcade = (() => {
  const directions = { LEFT: DIR_LEFT, RIGHT: DIR_RIGHT, UP: DIR_UP, DOWN: DIR_DOWN };
  function ready() {
    for (let i = 0; i < 3600; i++) {
      if (state === playState || state === overState) return;
      state.update();
    }
    throw new Error("Simulator failed to enter a playable state");
  }

  function observe() {
    ready();
    const done = state === overState;
    let frame = null;
    if (!done) {
      renderer.beginFrame();
      state.draw();
      renderer.endFrame();
      frame = document.querySelector("#canvas").toDataURL("image/png");
    }
    return {frame, done, score: getScore()};
  }

  return {
    start({seed, ms}) {
      executive.stop();
      let value = seed >>> 0;
      Math.random = () => {
        value = (Math.imul(1664525, value) + 1013904223) >>> 0;
        return value / 4294967296;
      };
      gameMode = ms ? GAME_MSPACMAN : GAME_PACMAN;
      practiceMode = false;
      switchState(newGameState);
      return observe();
    },
    step({move, frames}) {
      if (move === "NOOP") pacman.clearInputDir();
      else pacman.setInputDir(directions[move]);
      for (let i = 0; i < frames && state === playState; i++) state.update();
      return observe();
    },
  };
})();
