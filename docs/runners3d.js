// ログイン画面の、走る2人（3D 版）。Three.js で、体の部品（カプセル・球）を組み立てて関節を動かす。
// 読みこめないとき（オフラインなど）は、app.js の 2D の絵がそのまま使われる。
import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";

const SKIN = 0xffd9c4;
const LOOKS = {
  girl: { hair: 0x8a5544, shirt: 0xff9fbb, bottom: 0xb9a3f0, shoe: 0xff8fb0, sole: 0xffffff, tie: 0xff6f9c },
  boy: { hair: 0x5a3c2e, shirt: 0x86d9bb, bottom: 0x8fb8f2, shoe: 0x6f9ef0, sole: 0xffffff, cap: 0x7aa7f2 },
};
const mat = (color, roughness = 0.55) => new THREE.MeshStandardMaterial({ color, roughness, metalness: 0 });

function mesh(geometry, material, parent, [x, y, z] = [0, 0, 0]) {
  const m = new THREE.Mesh(geometry, material);
  m.position.set(x, y, z); m.castShadow = true; m.receiveShadow = true;
  parent.add(m);
  return m;
}
const capsule = (r, len) => new THREE.CapsuleGeometry(r, len, 8, 18);
const sphere = (r, w = 28, h = 20, ...rest) => new THREE.SphereGeometry(r, w, h, ...rest);
function joint(parent, [x, y, z]) { const g = new THREE.Group(); g.position.set(x, y, z); parent.add(g); return g; }

// 1人ぶんの体を作る。右（+x）に向かって走る。高さは約 1.8
export function createRunner(kind) {
  const L = LOOKS[kind], skin = mat(SKIN, 0.6), shirt = mat(L.shirt), bottom = mat(L.bottom), hairM = mat(L.hair, 0.45);
  const root = new THREE.Group();
  const hips = joint(root, [0, 0.9, 0]);
  mesh(new THREE.CylinderGeometry(0.155, 0.175, 0.22, 24), bottom, hips, [0, -0.02, 0]);       // 短パン（こし）
  const spine = joint(hips, [0, 0.06, 0]);
  const body = mesh(capsule(0.155, 0.26), shirt, spine, [0, 0.25, 0]);                         // 体（シャツ）
  body.scale.set(1.0, 1, 1.18);
  mesh(new THREE.CylinderGeometry(0.05, 0.055, 0.12, 16), skin, spine, [0.01, 0.55, 0]);      // 首
  const head = joint(spine, [0.02, 0.74, 0]);
  mesh(sphere(0.2, 36, 28), skin, head);                                                     // 頭
  // 髪: 上のぼうし形 ＋ うしろ半分
  mesh(sphere(0.212, 36, 20, 0, Math.PI * 2, 0, Math.PI * 0.4), hairM, head, [-0.005, 0.012, 0]);
  const back = mesh(sphere(0.214, 36, 24, -Math.PI / 2, Math.PI, 0, Math.PI * (kind === "girl" ? 0.74 : 0.62)), hairM, head, [-0.01, 0, 0]);
  back.material = hairM.clone(); back.material.side = THREE.DoubleSide;
  if (kind === "girl") {                                                                        // 前がみ（ふちを少しもり上げる）
    for (const z of [-1, 1]) mesh(sphere(0.07, 16, 12), hairM, head, [0.14, 0.12, z * 0.08]).scale.set(0.7, 0.6, 1.1);
    mesh(sphere(0.07, 16, 12), hairM, head, [0.16, 0.13, 0]).scale.set(0.6, 0.55, 1.2);
  }
  // 顔
  const black = mat(0x3a3050, 0.3), white = new THREE.MeshBasicMaterial({ color: 0xffffff }), cheek = mat(0xff9fb5, 0.8);
  for (const z of [-1, 1]) {
    mesh(sphere(0.034, 16, 12), black, head, [0.178, 0.0, z * 0.075]).scale.set(0.55, 1.25, 0.85);   // 目
    mesh(sphere(0.011, 8, 6), white, head, [0.196, 0.016, z * 0.07]);                                // 目の光
    mesh(sphere(0.04, 16, 10), cheek, head, [0.165, -0.065, z * 0.115]).scale.set(0.35, 0.55, 1);   // ほっぺ
    mesh(sphere(0.045, 14, 10), skin, head, [-0.005, -0.01, z * 0.2]).scale.set(0.6, 1, 0.5);      // 耳
  }
  mesh(sphere(0.022, 12, 8), skin, head, [0.2, -0.035, 0]);                                        // 鼻
  const mouth = mesh(new THREE.TorusGeometry(0.028, 0.008, 8, 16, Math.PI), mat(0xd0607e, 0.5), head, [0.186, -0.085, 0]);
  mouth.rotation.set(0, Math.PI / 2, Math.PI);                                                    // にっこり口
  let tail = null;
  if (kind === "girl") {                                                                         // ポニーテール
    tail = joint(head, [-0.17, 0.1, 0]);
    mesh(new THREE.TorusGeometry(0.04, 0.016, 8, 18), mat(L.tie), tail).rotation.y = Math.PI / 2;
    const t1 = mesh(capsule(0.078, 0.2), hairM, tail, [-0.06, -0.12, 0]); t1.rotation.z = -0.45;
    const t2 = mesh(capsule(0.055, 0.14), hairM, tail, [-0.12, -0.29, 0]); t2.rotation.z = -0.15;
  } else {                                                                                       // キャップ
    const capM = mat(L.cap, 0.5);
    const crown = mesh(sphere(0.226, 36, 18, 0, Math.PI * 2, 0, Math.PI * 0.46), capM, head, [-0.01, 0.035, 0]);
    crown.material = capM.clone(); crown.material.side = THREE.DoubleSide;
    const visor = mesh(new THREE.CylinderGeometry(0.19, 0.19, 0.02, 28, 1, false, 0, Math.PI), capM, head, [0.1, 0.075, 0]);
    visor.rotation.set(0, 0, -0.18); visor.scale.set(1, 1, 0.95);
    mesh(sphere(0.032, 10, 8), capM, head, [-0.01, 0.262, 0]);
  }
  // 腕
  const arms = [-1, 1].map(z => {
    const shoulder = joint(spine, [0.0, 0.43, z * 0.2]);
    mesh(new THREE.CylinderGeometry(0.075, 0.07, 0.13, 16), shirt, shoulder, [0, -0.04, 0]);    // そで
    mesh(capsule(0.052, 0.2), skin, shoulder, [0, -0.14, 0]);
    const elbow = joint(shoulder, [0, -0.27, 0]);
    mesh(capsule(0.046, 0.18), skin, elbow, [0, -0.11, 0]);
    mesh(sphere(0.06, 16, 12), skin, elbow, [0, -0.25, 0]).scale.set(1, 1.1, 0.8);            // 手
    return { shoulder, elbow, z };
  });
  // 足
  const legs = [-1, 1].map(z => {
    const hip = joint(hips, [0, -0.05, z * 0.09]);
    mesh(new THREE.CylinderGeometry(0.095, 0.09, 0.17, 18), bottom, hip, [0, -0.07, 0]);        // 短パンのすそ
    mesh(capsule(0.072, 0.28), skin, hip, [0, -0.2, 0]);
    const knee = joint(hip, [0, -0.41, 0]);
    mesh(capsule(0.06, 0.28), skin, knee, [0, -0.18, 0]);
    mesh(new THREE.CylinderGeometry(0.06, 0.058, 0.06, 14), mat(0xffffff, 0.7), knee, [0, -0.36, 0]);   // くつした
    const shoe = mesh(capsule(0.058, 0.13), mat(L.shoe, 0.45), knee, [0.06, -0.42, 0]);
    shoe.rotation.z = Math.PI / 2; shoe.scale.set(1, 1, 1.15);
    mesh(new THREE.BoxGeometry(0.25, 0.025, 0.12), mat(L.sole, 0.7), knee, [0.06, -0.47, 0]);    // くつの底
    return { hip, knee, z };
  });
  root.userData = { hips, spine, head, tail, arms, legs, kind };
  return root;
}

// t 秒のときのポーズにする（Python 版と同じ考え方: ひざは足を前に出すときに大きく曲がる）
export function pose(runner, t) {
  const { hips, spine, head, tail, arms, legs, kind } = runner.userData;
  const ph = t / 0.62 * Math.PI * 2 + (kind === "boy" ? 1.3 : 0);
  hips.position.y = 0.86 + 0.035 * Math.cos(2 * ph);
  hips.rotation.y = -0.12 * Math.sin(ph);
  spine.rotation.set(0, 0.22 * Math.sin(ph), -0.16);          // 少し前かがみ、肩は足と反対にひねる
  head.rotation.set(0, -0.1 * Math.sin(ph), 0.12);
  legs.forEach(({ hip, knee, z }) => {
    const p = ph + (z > 0 ? 0 : Math.PI);
    hip.rotation.z = 0.62 * Math.sin(p);
    knee.rotation.z = -(0.18 + 1.45 * (0.5 + 0.5 * Math.cos(p)) ** 2);
  });
  arms.forEach(({ shoulder, elbow, z }) => {
    const p = ph + (z > 0 ? Math.PI : 0);
    shoulder.rotation.set(z * 0.12, 0, 0.7 * Math.sin(p));
    elbow.rotation.z = 1.45 + 0.15 * Math.sin(p);
  });
  if (tail) tail.rotation.set(0.3 * Math.sin(ph), 0, -0.55 - 0.3 * Math.sin(2 * ph));   // うしろにはねる
}

// 舞台（光・かげ・カメラ）を作る。描く大きさに合わせて setSize する
export function createStage(canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, preserveDrawingBuffer: true });
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.15;
  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xfff4fb, 0xd8c8ee, 1.6));
  const sun = new THREE.DirectionalLight(0xffffff, 2.2);
  sun.position.set(2.5, 5, 4); sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024); sun.shadow.radius = 6;
  Object.assign(sun.shadow.camera, { left: -3, right: 3, top: 3, bottom: -1, near: 0.5, far: 15 });
  scene.add(sun);
  const rim = new THREE.DirectionalLight(0xffd6e8, 1.2); rim.position.set(-4, 3, -3); scene.add(rim);   // ふちの光
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(20, 20), new THREE.ShadowMaterial({ opacity: 0.16, color: 0x5a4e78 }));
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  const camera = new THREE.PerspectiveCamera(26, 1, 0.1, 50);
  const girl = createRunner("girl"), boy = createRunner("boy");
  girl.position.set(-0.75, 0, 0.35); boy.position.set(0.75, 0, -0.35);
  scene.add(girl, boy);
  return { renderer, scene, camera, girl, boy };
}

// カメラを、ななめ前から見る位置に置く。groundY（0〜1）: 足もとが画面のどの高さに来るか、size: 人の高さ（画面の高さに対する割合）
export function aim(stage, w, h, { groundY = 0.9, size = 0.4, angle = 38 } = {}) {
  const { camera } = stage, a = angle * Math.PI / 180;
  const visible = 1.85 / size, d = visible / (2 * Math.tan(camera.fov * Math.PI / 360));
  camera.aspect = w / h; camera.clearViewOffset();
  camera.position.set(Math.sin(a) * d, 0.9 + d * 0.12, Math.cos(a) * d);
  camera.lookAt(0, 0.9, 0); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  const p = new THREE.Vector3(0, 0, 0).project(camera);
  const y0 = (1 - p.y) / 2 * h;                 // ずらす前に、足もと（原点）が画面のどこに映るか
  camera.setViewOffset(w, h, 0, y0 - groundY * h, w, h);  // 足もとを groundY の高さへ
  camera.updateProjectionMatrix();
}

// ログイン画面で動かす
function start() {
  const cv = document.getElementById("runners3d");
  if (!cv) return;
  const stage = createStage(cv);
  window.RUNNERS_3D = true;                     // app.js の 2D の絵は止める
  document.getElementById("runners")?.remove();
  let size = "";
  (function frame(now) {
    const login = document.getElementById("login");
    if (login && !login.hidden) {
      const w = cv.clientWidth, h = cv.clientHeight;
      if (size !== `${w}x${h}`) {
        size = `${w}x${h}`;
        stage.renderer.setPixelRatio(window.devicePixelRatio || 1);
        stage.renderer.setSize(w, h, false);
        const k = Math.max(w / 400, h / 380), ground = (h - 380 * k + 352 * k) / h;   // 背景の道の高さにそろえる
        aim(stage, w, h, { groundY: ground, size: 150 * k / h });
      }
      pose(stage.girl, now / 1000); pose(stage.boy, now / 1000);
      stage.renderer.render(stage.scene, stage.camera);
    }
    requestAnimationFrame(frame);
  })(performance.now());
}
if (document.getElementById("runners3d")) start();
