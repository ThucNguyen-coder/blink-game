// eye.js - NHẬN DIỆN MẮT bản web (chuyển từ blink_detector.py)
// Phần EyeRecognizer là logic thuần; startEye() mới dùng webcam + MediaPipe.
export class EyeRecognizer {
  constructor(longCloseTime = 0.3) {
    this.longCloseTime = longCloseTime;
    this.baseline = [0.05, 0.05];
    this.closedLevel = [0.8, 0.8];
    this.closeThr = [0, 0]; this.openThr = [0, 0];
    this.closed = [false, false];
    this.bothSince = null; this.fired = false; this.lastT = null;
    this.recompute(0); this.recompute(1);
  }
  recompute(i) {
    const gap = this.closedLevel[i] - this.baseline[i];
    this.closeThr[i] = this.baseline[i] + gap * 0.6;
    this.openThr[i] = this.baseline[i] + gap * 0.4;
  }
  calibrate(open, shut) {      // open, shut: [trái, phải]
    if (shut[0] - open[0] < 0.15 || shut[1] - open[1] < 0.15) return false;
    this.baseline = [...open]; this.closedLevel = [...shut];
    this.recompute(0); this.recompute(1);
    return true;
  }
  // Trả về true đúng 1 lần khi nhắm cả 2 mắt đủ lâu
  update(t, scores) {
    const dt = this.lastT === null ? 0 : Math.max(0, t - this.lastT);
    this.lastT = t;
    for (let i = 0; i < 2; i++) {
      if (this.closed[i] && scores[i] <= this.openThr[i]) this.closed[i] = false;
      else if (!this.closed[i] && scores[i] >= this.closeThr[i]) this.closed[i] = true;
    }
    const both = this.closed[0] && this.closed[1];
    let long = false;
    if (!both) this.bothSince = null;
    else if (this.bothSince === null) { this.bothSince = t; this.fired = false; }
    else if (!this.fired && t - this.bothSince >= this.longCloseTime) { long = this.fired = true; }
    if (!both) {
      for (let i = 0; i < 2; i++) {     // baseline tự thích nghi
        const tau = scores[i] < this.baseline[i] ? 0.3 : 4.0;
        const next = this.baseline[i] + (scores[i] - this.baseline[i]) * (1 - Math.exp(-dt / tau));
        this.baseline[i] = Math.min(next, this.closedLevel[i] - 0.15);
        this.recompute(i);
      }
    }
    return long;
  }
  hold(t) { return this.bothSince === null ? 0 : Math.min(1, (t - this.bothSince) / this.longCloseTime); }
}

const MP = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14";

// Mở webcam, nạp model. onLongClose() được gọi khi người chơi nhắm đủ lâu.
export async function startEye(video, onLongClose) {
  const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 }, audio: false });
  try {
    video.srcObject = stream;
    await video.play();
    const { FaceLandmarker, FilesetResolver } = await import(MP + "/vision_bundle.mjs");
    const files = await FilesetResolver.forVisionTasks(MP + "/wasm");
    const landmarker = await FaceLandmarker.createFromOptions(files, {
      baseOptions: { modelAssetPath: "model/face_landmarker.task" },
      runningMode: "VIDEO", numFaces: 1, outputFaceBlendshapes: true,
    });
    const eye = { recognizer: new EyeRecognizer(), scores: [0, 0], face: false, lastFace: performance.now() / 1000 };
    let lastVideoTime = -1;
    eye.poll = () => {          // gọi mỗi khung hình từ vòng lặp game
      if (video.readyState < 2 || video.currentTime === lastVideoTime) return;
      lastVideoTime = video.currentTime;
      const now = performance.now();
      const shapes = landmarker.detectForVideo(video, now).faceBlendshapes?.[0];
      eye.face = !!shapes;
      if (!shapes) return;
      const get = name => shapes.categories.find(c => c.categoryName === name).score;
      eye.scores = [get("eyeBlinkLeft"), get("eyeBlinkRight")];
      eye.lastFace = now / 1000;
      if (eye.recognizer.update(now / 1000, eye.scores)) onLongClose();
    };
    return eye;
  } catch (err) {
    stream.getTracks().forEach(t => t.stop());
    throw err;
  }
}
