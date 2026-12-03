// Déformation de la figure "planche" à partir du maillage de base v5.
// Les poids sont calculés sur les coordonnées d'origine : on ne fait que déplacer des sommets,
// la topologie low poly (5708 triangles) reste identique.
(function (root) {
  var DEFAULTS = {
    retro: 6,        // rétroversion du bassin, 0..10
    protraction: 6,  // protraction scapulaire, 0..10
    jambes: 3,       // élévation des jambes autour de la hanche, en degrés
    inclinaison: 0,  // inclinaison du corps autour des poignets, en degrés (+ = tête basse, pieds hauts)
    tete: 0,         // flexion de la tête, en degrés (+ = menton vers le sol)
    longueur: 150    // longueur totale à l'export, en mm
  };

  function ss(a, b, x) {
    var t = (x - a) / (b - a);
    t = t < 0 ? 0 : t > 1 ? 1 : t;
    return t * t * (3 - 2 * t);
  }
  function band(x, a, b, c, d) { return ss(a, b, x) * (1 - ss(c, d, x)); }
  function interp(x, xs, ys) {
    if (x <= xs[0]) return ys[0];
    for (var i = 1; i < xs.length; i++) {
      if (x <= xs[i]) { var t = (x - xs[i - 1]) / (xs[i] - xs[i - 1]); return ys[i - 1] + t * (ys[i] - ys[i - 1]); }
    }
    return ys[ys.length - 1];
  }
  function rot(p, hx, hz, th) {
    var rx = p[0] - hx, rz = p[2] - hz, c = Math.cos(th), s = Math.sin(th);
    p[0] = hx + c * rx + s * rz;
    p[2] = hz - s * rx + c * rz;
  }

  // base : Float32Array/Array de sommets [x,y,z,...] ; renvoie un nouveau Float32Array
  function deform(base, params) {
    var P = Object.assign({}, DEFAULTS, params || {});
    var n = base.length / 3, out = new Float32Array(base.length);
    var kr = P.retro / 6, kp = P.protraction / 6;
    var glute = 1 - 0.05 * P.retro, absIn = 1.0 * kr;
    var hump = 3.5 * kp, spine = 1.5 * kp, shDown = 1.5 * kp;
    var rad = Math.PI / 180, zc = 38.5, p = [0, 0, 0];
    var minZ = Infinity, minX = Infinity, maxX = -Infinity;

    for (var i = 0; i < n; i++) {
      var X = base[3 * i], Y = base[3 * i + 1], Z = base[3 * i + 2], aY = Math.abs(Y);
      var body = Z > 26 ? 1 : 0;
      p[0] = X; p[1] = Y; p[2] = Z;

      // 1) Rétroversion : fessiers aplatis + abdos rentrés
      var w = band(X, 58, 68, 86, 96) * (Z > zc ? 1 : 0) * body;
      if (w > 0) p[2] = zc + (Z - zc) * (1 - (1 - glute) * w);
      p[2] += absIn * band(X, 80, 88, 100, 110) * ss(36, 30, Z) * (Z > 26 ? 1 : 0) * ss(13, 8, aY);

      // 2) Protraction : haut du dos arrondi, colonne pleine, épaules vers le sol
      var top = ss(36, 42, Z);
      var prof = interp(X, [80, 90, 100, 108, 116, 124, 132], [0, 1.2, 2.0, 3.3, 3.8, 2.4, 0]) / 3.8;
      p[2] += hump * prof * top * ss(14, 4, aY);
      p[2] += spine * interp(X, [96, 106, 122, 130], [0, 1, 1, 0]) * top * ss(6, 0, aY);
      p[2] -= shDown * band(X, 104, 112, 122, 128) * ss(11, 16, aY) * ss(28, 36, Z);

      // 3) Jambes : rotation autour de la hanche
      var th = P.jambes * rad * (1 - ss(76, 92, X)) * body;
      if (th) rot(p, 86, 38.5, th);

      // 4) Tête : flexion autour du cou
      var tt = P.tete * rad * ss(122, 132, X) * body;
      if (tt) rot(p, 127, 37, tt);

      // 5) Inclinaison globale autour des poignets (les mains restent au sol)
      var ti = P.inclinaison * rad * ss(8, 24, Z);
      if (ti) rot(p, 100, 4, ti);

      out[3 * i] = p[0]; out[3 * i + 1] = p[1]; out[3 * i + 2] = p[2];
      if (p[2] < minZ) minZ = p[2];
      if (p[0] < minX) minX = p[0];
      if (p[0] > maxX) maxX = p[0];
    }
    // Reposer au sol puis mettre à l'échelle demandée
    var k = P.longueur / (maxX - minX);
    for (var j = 0; j < n; j++) {
      out[3 * j] = (out[3 * j] - minX) * k;
      out[3 * j + 1] *= k;
      out[3 * j + 2] = (out[3 * j + 2] - minZ) * k;
    }
    return out;
  }

  // STL binaire à partir de sommets + faces indexées
  function toSTL(verts, faces) {
    var nf = faces.length / 3, buf = new ArrayBuffer(84 + 50 * nf), dv = new DataView(buf);
    var head = 'planche - editeur de figure';
    for (var h = 0; h < head.length; h++) dv.setUint8(h, head.charCodeAt(h));
    dv.setUint32(80, nf, true);
    var o = 84;
    for (var f = 0; f < nf; f++) {
      var a = faces[3 * f] * 3, b = faces[3 * f + 1] * 3, c = faces[3 * f + 2] * 3;
      var ux = verts[b] - verts[a], uy = verts[b + 1] - verts[a + 1], uz = verts[b + 2] - verts[a + 2];
      var vx = verts[c] - verts[a], vy = verts[c + 1] - verts[a + 1], vz = verts[c + 2] - verts[a + 2];
      var nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
      var l = Math.hypot(nx, ny, nz) || 1;
      dv.setFloat32(o, nx / l, true); dv.setFloat32(o + 4, ny / l, true); dv.setFloat32(o + 8, nz / l, true);
      o += 12;
      [a, b, c].forEach(function (q) {
        dv.setFloat32(o, verts[q], true); dv.setFloat32(o + 4, verts[q + 1], true); dv.setFloat32(o + 8, verts[q + 2], true);
        o += 12;
      });
      o += 2;
    }
    return new Uint8Array(buf);
  }

  // Archive .zip sans compression (le format .stl seul n'est pas téléchargeable depuis la page)
  var CRC = (function () {
    var t = new Uint32Array(256);
    for (var n = 0; n < 256; n++) { var c = n; for (var k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; }
    return t;
  })();
  function crc32(u8) { var c = 0xFFFFFFFF; for (var i = 0; i < u8.length; i++) c = CRC[(c ^ u8[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }
  function zip(files) { // [{name, data:Uint8Array}]
    var enc = new TextEncoder(), parts = [], central = [], off = 0;
    files.forEach(function (f) {
      var nm = enc.encode(f.name), crc = crc32(f.data), sz = f.data.length;
      var lh = new DataView(new ArrayBuffer(30));
      lh.setUint32(0, 0x04034b50, true); lh.setUint16(4, 20, true); lh.setUint16(8, 0, true);
      lh.setUint32(14, crc, true); lh.setUint32(18, sz, true); lh.setUint32(22, sz, true); lh.setUint16(26, nm.length, true);
      parts.push(new Uint8Array(lh.buffer), nm, f.data);
      var ch = new DataView(new ArrayBuffer(46));
      ch.setUint32(0, 0x02014b50, true); ch.setUint16(4, 20, true); ch.setUint16(6, 20, true);
      ch.setUint32(16, crc, true); ch.setUint32(20, sz, true); ch.setUint32(24, sz, true);
      ch.setUint16(28, nm.length, true); ch.setUint32(42, off, true);
      central.push(new Uint8Array(ch.buffer), nm);
      off += 30 + nm.length + sz;
    });
    var csize = central.reduce(function (s, x) { return s + x.length; }, 0);
    var end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054b50, true); end.setUint16(8, files.length, true); end.setUint16(10, files.length, true);
    end.setUint32(12, csize, true); end.setUint32(16, off, true);
    return new Blob(parts.concat(central, [new Uint8Array(end.buffer)]), { type: 'application/zip' });
  }

  var api = { DEFAULTS: DEFAULTS, deform: deform, toSTL: toSTL, zip: zip };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.Planche = api;
})(this);
