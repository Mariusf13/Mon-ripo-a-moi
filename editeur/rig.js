// Moteur de pose de la figure "planche" : squelette + volumes musculaires.
// Chaque sommet suit ses os (skinning). Les mains restent à plat, à leur place au sol :
// le corps se replace autour d'elles, comme dans la vraie figure.
(function (root) {
  var POSE = [
    // clé, libellé, min, max, pas, défaut, unité, aide
    ['bassin', 'Bascule du bassin', -15, 25, 1, 10, '°', 'Rétroversion (+) : le sacrum se range sous le corps, le pubis remonte vers les côtes, les lombaires s’arrondissent. Antéversion (−) : cambrure.'],
    ['lombaires', 'Bas du dos', -15, 20, 1, 0, '°', 'Arrondi (+) ou cambré (−), en plus de la bascule du bassin.'],
    ['dos', 'Haut du dos', -10, 20, 1, 4, '°', 'Arrondi de la colonne thoracique (cyphose).'],
    ['protraction', 'Protraction des omoplates', 0, 10, 0.5, 5, '', 'Les omoplates glissent vers l’avant : le dos monte entre les bras, le sol est repoussé.'],
    ['depression', 'Épaules basses', -5, 10, 0.5, 2, '', 'Omoplates abaissées vers le bassin (+) ou haussées vers les oreilles (−).'],
    ['penche', 'Penché avant', -10, 25, 1, 0, '°', 'Angle des bras par rapport au tronc : épaules plus loin devant les mains.'],
    ['coudes', 'Flexion des coudes', 0, 45, 1, 0, '°', '0 = bras tendus (full planche).'],
    ['jambes', 'Élévation des jambes', -10, 15, 0.5, 0, '°', 'Direction des jambes. Positif = pieds plus hauts.'],
    ['pieds', 'Pointe des pieds', -40, 20, 1, 0, '°', 'Rotation à la cheville. Négatif = orteils vers le sol.'],
    ['tete', 'Flexion de la tête', -20, 25, 1, 0, '°', 'Positif = menton vers le sol.'],
    ['inclinaison', 'Inclinaison du corps', -12, 12, 0.5, 0, '°', 'Bascule de tout le corps autour des poignets. Positif = tête basse, pieds hauts.']
  ];
  var BODY = [
    ['deltoides', 'Deltoïdes', -10, 10, 1, 0, '', 'Volume des épaules.'],
    ['biceps', 'Biceps', -10, 10, 1, 0, '', ''],
    ['triceps', 'Triceps', -10, 10, 1, 0, '', ''],
    ['avantbras', 'Avant-bras', -10, 10, 1, 0, '', ''],
    ['bras', 'Épaisseur des bras', -10, 10, 1, 0, '', 'Tout le bras, sans viser un muscle.'],
    ['longBras', 'Longueur des bras', 85, 115, 1, 100, '%', ''],
    ['dorsaux', 'Dorsaux', -10, 10, 1, 0, '', 'Largeur du dos sous les aisselles.'],
    ['ventre', 'Ventre rentré', -10, 10, 1, 3, '', 'Gainage abdominal.'],
    ['fessiers', 'Fessiers', -10, 10, 1, 0, '', 'Volume seul. La bascule se règle dans la posture.'],
    ['largeurBassin', 'Largeur du bassin', -10, 10, 1, 0, '', ''],
    ['cuisses', 'Cuisses', -10, 10, 1, 0, '', ''],
    ['mollets', 'Mollets', -10, 10, 1, 0, '', ''],
    ['longJambes', 'Longueur des jambes', 80, 120, 1, 100, '%', ''],
    ['longPieds', 'Longueur des pieds', 60, 120, 1, 100, '%', 'Raccourcit (−) ou allonge (+) le pied depuis la cheville.']
  ];
  var SHORT = [
    ['shortLongueur', 'Longueur du short', -10, 10, 1, 0, '', 'L’ourlet descend vers le genou (+) ou remonte vers la hanche (−).'],
    ['shortCeinture', 'Hauteur de la ceinture', -10, 10, 1, 0, '', 'Taille haute (+, vers le nombril) ou basse (−).'],
    ['shortAmpleur', 'Ampleur', -10, 10, 1, 0, '', 'Short ample (+) ou moulant (−). La ceinture reste ajustée.'],
    ['shortEvasement', 'Évasement du bas', 0, 10, 1, 0, '', 'Le bas des jambes du short s’ouvre.']
  ];
  var SIZE = [['longueur', 'Longueur totale', 50, 300, 5, 150, ' mm', '']];
  var MORPH_KEY = { deltoides: 'deltoides', biceps: 'biceps', triceps: 'triceps', avantbras: 'avantbras', bras: 'bras',
    dorsaux: 'dorsaux', ventre: 'ventre', fessiers: 'fessiers', largeurBassin: 'bassin', cuisses: 'cuisses', mollets: 'mollets',
    shortAmpleur: 'short_ampleur', shortEvasement: 'short_evasement' };
  var DEFAULTS = {};
  POSE.concat(BODY, SHORT, SIZE).forEach(function (c) { DEFAULTS[c[0]] = c[5]; });
  var NEUTRAL = {};
  POSE.concat(BODY, SHORT, SIZE).forEach(function (c) { NEUTRAL[c[0]] = (c[6] === '%') ? 100 : (c[0] === 'longueur' ? 150 : 0); });

  function Rig(data) {
    this.v0 = new Float32Array(data.v);
    this.faces = data.f;
    this.n = this.v0.length / 3;
    this.bones = data.bones;
    this.bi = {};
    var self = this;
    this.bones.forEach(function (b, i) {
      self.bi[b.name] = i;
      var d = [b.tail[0] - b.head[0], b.tail[1] - b.head[1], b.tail[2] - b.head[2]];
      var l = Math.hypot(d[0], d[1], d[2]);
      b.u = [d[0] / l, d[1] / l, d[2] / l];
    });
    // poids à plat
    var wi = [], ww = [], off = [0];
    data.w.forEach(function (l) {
      var sum = l.reduce(function (a, p) { return a + p[1]; }, 0);
      l.forEach(function (p) { wi.push(p[0]); ww.push(p[1] / sum); }); off.push(wi.length);
    });
    this.wi = Int32Array.from(wi); this.ww = Float32Array.from(ww); this.off = Int32Array.from(off);
    this.morphs = data.morphs;
    this.zones = data.zones || { hem: [], waist: [] };
  }

  Rig.prototype.pose = function (params) {
    var P = Object.assign({}, DEFAULTS, params || {});
    var rad = Math.PI / 180, B = this.bones, bi = this.bi, nb = B.length;
    // 1) angles du monde (rotation autour de l'axe Y ; + = tête vers le sol / pieds vers le haut)
    var th = new Float64Array(nb), st = new Float64Array(nb).fill(1);
    var tilt = P.inclinaison * rad;
    th[bi.chest] = tilt;
    th[bi.head] = tilt + P.tete * rad;
    th[bi.thorax] = th[bi.chest] - P.dos * rad;
    th[bi.lumbar] = th[bi.thorax] - (P.lombaires + 0.5 * P.bassin) * rad;
    th[bi.pelvis] = th[bi.lumbar] - 0.5 * P.bassin * rad;
    th[bi.thigh] = tilt + P.jambes * rad;          // les jambes gardent leur direction : la hanche compense
    th[bi.shin] = th[bi.thigh];
    th[bi.foot] = th[bi.shin] + P.pieds * rad;
    st[bi.thigh] = st[bi.shin] = P.longJambes / 100;
    st[bi.foot] = P.longPieds / 100;
    ['R', 'L'].forEach(function (s) {
      th[bi['scap' + s]] = tilt;
      th[bi['humerus' + s]] = tilt + P.penche * rad;
      th[bi['forearm' + s]] = th[bi['humerus' + s]] - P.coudes * rad;
      th[bi['hand' + s]] = 0;                         // mains à plat
      st[bi['humerus' + s]] = st[bi['forearm' + s]] = P.longBras / 100;
    });
    var cs = new Float64Array(nb), sn = new Float64Array(nb);
    for (var b = 0; b < nb; b++) { cs[b] = Math.cos(th[b]); sn[b] = Math.sin(th[b]); }
    function xf(b, x, y, z, out) { // R(b) * S(b) * (x,y,z)
      var u = B[b].u, k = (st[b] - 1) * (u[0] * x + u[1] * y + u[2] * z);
      x += k * u[0]; y += k * u[1]; z += k * u[2];
      out[0] = x * cs[b] + z * sn[b]; out[1] = y; out[2] = -x * sn[b] + z * cs[b];
    }
    // 2) positions des têtes d'os (cinématique directe depuis la poitrine)
    var head = new Array(nb), tmp = [0, 0, 0];
    var order = [];
    (function visit(parent) { B.forEach(function (bb, i) { if (bb.parent === parent) { order.push(i); visit(bb.name); } }); })(null);
    order.forEach(function (i) {
      var bb = B[i];
      if (!bb.parent) { head[i] = bb.head.slice(); return; }
      var p = bi[bb.parent], ph = B[p].head;
      xf(p, bb.head[0] - ph[0], bb.head[1] - ph[1], bb.head[2] - ph[2], tmp);
      head[i] = [head[p][0] + tmp[0], head[p][1] + tmp[1], head[p][2] + tmp[2]];
      if (bb.name.indexOf('scap') === 0) { // omoplates : glissement (repère du tronc)
        var side = bb.head[1] < 0 ? -1 : 1;
        var lx = -0.3 * P.depression, ly = side * 0.15 * P.protraction, lz = -0.4 * P.protraction;
        head[i][0] += lx * cs[p] + lz * sn[p]; head[i][1] += ly; head[i][2] += -lx * sn[p] + lz * cs[p];
      }
    });
    // 3) les mains restent à leur place : on replace tout le corps
    var hr = bi.handR, hl = bi.handL;
    var tx = (B[hr].head[0] + B[hl].head[0] - head[hr][0] - head[hl][0]) / 2;
    var ty = (B[hr].head[1] + B[hl].head[1] - head[hr][1] - head[hl][1]) / 2;
    var tz = (B[hr].head[2] + B[hl].head[2] - head[hr][2] - head[hl][2]) / 2;
    for (var h = 0; h < nb; h++) { head[h][0] += tx; head[h][1] += ty; head[h][2] += tz; }

    // 4) short : l'ourlet et la ceinture glissent le long du corps (remappage le long de X)
    var v = Float32Array.from(this.v0), M = this.morphs;
    function remap(idx, a, c0, c1, b) { // [a,c0] -> [a,c1] et [c0,b] -> [c1,b]
      if (c1 === c0) return;
      for (var z = 0; z < idx.length; z++) {
        var q = idx[z] * 3, x = v[q];
        if (x <= a || x >= b) continue;
        v[q] = x <= c0 ? a + (x - a) * (c1 - a) / (c0 - a) : c1 + (x - c0) * (b - c1) / (b - c0);
      }
    }
    remap(this.zones.hem, 50, 63.5, 63.5 - 0.7 * P.shortLongueur, 75);
    remap(this.zones.waist, 80, 91.35, 91.35 + 0.45 * P.shortCeinture, 103);
    // 5) volumes (morphs)
    var amounts = { bosse: P.protraction / 10 };
    Object.keys(MORPH_KEY).forEach(function (k) { amounts[MORPH_KEY[k]] = P[k] / 10; });
    // quand le bassin bascule en arrière et que les lombaires s'arrondissent, la paroi abdominale se raccourcit et rentre
    amounts.ventre += Math.max(0, P.bassin + P.lombaires) / 25 * 0.8;
    Object.keys(amounts).forEach(function (name) {
      var a = amounts[name], mm = M[name];
      if (!a || !mm) return;
      for (var j = 0; j < mm.i.length; j++) {
        var q = mm.i[j] * 3;
        v[q] += a * mm.d[3 * j]; v[q + 1] += a * mm.d[3 * j + 1]; v[q + 2] += a * mm.d[3 * j + 2];
      }
    });
    // 6) skinning
    var out = new Float32Array(v.length), o = [0, 0, 0];
    var minX = Infinity, maxX = -Infinity, minZ = Infinity;
    for (var i = 0; i < this.n; i++) {
      var x = v[3 * i], y = v[3 * i + 1], z = v[3 * i + 2], ax = 0, ay = 0, az = 0;
      for (var k = this.off[i]; k < this.off[i + 1]; k++) {
        var bb2 = this.wi[k], w = this.ww[k], hb = B[bb2].head;
        xf(bb2, x - hb[0], y - hb[1], z - hb[2], o);
        ax += w * (head[bb2][0] + o[0]); ay += w * (head[bb2][1] + o[1]); az += w * (head[bb2][2] + o[2]);
      }
      out[3 * i] = ax; out[3 * i + 1] = ay; out[3 * i + 2] = az;
      if (ax < minX) minX = ax; if (ax > maxX) maxX = ax; if (az < minZ) minZ = az;
    }
    // 7) poser au sol et mettre à la longueur demandée
    var sc = P.longueur / (maxX - minX);
    for (var j2 = 0; j2 < this.n; j2++) {
      out[3 * j2] = (out[3 * j2] - minX) * sc; out[3 * j2 + 1] *= sc; out[3 * j2 + 2] = (out[3 * j2 + 2] - minZ) * sc;
    }
    return out;
  };

  function toSTL(verts, faces) {
    var nf = faces.length / 3, buf = new ArrayBuffer(84 + 50 * nf), dv = new DataView(buf);
    var headTxt = 'planche - atelier';
    for (var h = 0; h < headTxt.length; h++) dv.setUint8(h, headTxt.charCodeAt(h));
    dv.setUint32(80, nf, true);
    var o = 84;
    for (var f = 0; f < nf; f++) {
      var a = faces[3 * f] * 3, b = faces[3 * f + 1] * 3, c = faces[3 * f + 2] * 3;
      var ux = verts[b] - verts[a], uy = verts[b + 1] - verts[a + 1], uz = verts[b + 2] - verts[a + 2];
      var vx = verts[c] - verts[a], vy = verts[c + 1] - verts[a + 1], vz = verts[c + 2] - verts[a + 2];
      var nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, l = Math.hypot(nx, ny, nz) || 1;
      dv.setFloat32(o, nx / l, true); dv.setFloat32(o + 4, ny / l, true); dv.setFloat32(o + 8, nz / l, true); o += 12;
      [a, b, c].forEach(function (q) {
        dv.setFloat32(o, verts[q], true); dv.setFloat32(o + 4, verts[q + 1], true); dv.setFloat32(o + 8, verts[q + 2], true); o += 12;
      });
      o += 2;
    }
    return new Uint8Array(buf);
  }

  var CRC = (function () {
    var t = new Uint32Array(256);
    for (var n = 0; n < 256; n++) { var c = n; for (var k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; }
    return t;
  })();
  function crc32(u8) { var c = 0xFFFFFFFF; for (var i = 0; i < u8.length; i++) c = CRC[(c ^ u8[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }
  function zip(files) {
    var enc = new TextEncoder(), parts = [], central = [], off = 0;
    files.forEach(function (f) {
      var nm = enc.encode(f.name), crc = crc32(f.data), sz = f.data.length;
      var lh = new DataView(new ArrayBuffer(30));
      lh.setUint32(0, 0x04034b50, true); lh.setUint16(4, 20, true);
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

  // ---------------------------------------------------------------- lissage
  // Subdivision de Loop (surface lisse, maillage toujours étanche) + Taubin pour le niveau fort.
  // damp (0..1 par sommet) : 1 = lissage complet ; les mains, déjà détaillées, sont moins lissées.
  function buildLevel(faces, nv) {
    var map = new Map(), ea = [], eb = [], ec = [], ed = [], nf = faces.length / 3;
    var out = new Int32Array(faces.length * 4);
    function mid(a, b, opp) {
      var lo = a < b ? a : b, hi = a < b ? b : a, key = lo * nv + hi, idx = map.get(key);
      if (idx === undefined) { idx = ea.length; map.set(key, idx); ea.push(a); eb.push(b); ec.push(opp); ed.push(-1); }
      else ed[idx] = opp;
      return nv + idx;
    }
    for (var f = 0; f < nf; f++) {
      var i0 = faces[3 * f], i1 = faces[3 * f + 1], i2 = faces[3 * f + 2];
      var m01 = mid(i0, i1, i2), m12 = mid(i1, i2, i0), m20 = mid(i2, i0, i1), o = 12 * f;
      out[o] = i0; out[o + 1] = m01; out[o + 2] = m20;
      out[o + 3] = i1; out[o + 4] = m12; out[o + 5] = m01;
      out[o + 6] = i2; out[o + 7] = m20; out[o + 8] = m12;
      out[o + 9] = m01; out[o + 10] = m12; out[o + 11] = m20;
    }
    return { nv: nv, nvNew: nv + ea.length, ea: Int32Array.from(ea), eb: Int32Array.from(eb), ec: Int32Array.from(ec), ed: Int32Array.from(ed), faces: out };
  }
  function loopStep(L, pos, damp) {
    var nv = L.nv, E = L.ea.length, out = new Float32Array(L.nvNew * 3), nd = new Float32Array(L.nvNew);
    var sum = new Float64Array(nv * 3), val = new Int32Array(nv);
    for (var e = 0; e < E; e++) {
      var a = L.ea[e], b = L.eb[e];
      sum[3 * a] += pos[3 * b]; sum[3 * a + 1] += pos[3 * b + 1]; sum[3 * a + 2] += pos[3 * b + 2];
      sum[3 * b] += pos[3 * a]; sum[3 * b + 1] += pos[3 * a + 1]; sum[3 * b + 2] += pos[3 * a + 2];
      val[a]++; val[b]++;
    }
    for (var i = 0; i < nv; i++) {
      var n = val[i], beta = n > 3 ? 3 / (8 * n) : 3 / 16, d = damp[i];
      for (var k = 0; k < 3; k++) {
        var p = pos[3 * i + k], lp = (1 - n * beta) * p + beta * sum[3 * i + k];
        out[3 * i + k] = p + d * (lp - p);
      }
      nd[i] = d;
    }
    for (var e2 = 0; e2 < E; e2++) {
      var a2 = L.ea[e2], b2 = L.eb[e2], c = L.ec[e2], dd = L.ed[e2] < 0 ? c : L.ed[e2], de = (damp[a2] + damp[b2]) / 2, q = nv + e2;
      for (var k2 = 0; k2 < 3; k2++) {
        var m = (pos[3 * a2 + k2] + pos[3 * b2 + k2]) / 2;
        var le = 0.375 * (pos[3 * a2 + k2] + pos[3 * b2 + k2]) + 0.125 * (pos[3 * c + k2] + pos[3 * dd + k2]);
        out[3 * q + k2] = m + de * (le - m);
      }
      nd[q] = de;
    }
    return { pos: out, damp: nd };
  }
  function taubin(L, pos, damp, iters) {
    var nv = L.nvNew, E = L.ea2.length, acc = new Float64Array(nv * 3), val = new Int32Array(nv);
    for (var e = 0; e < E; e++) { val[L.ea2[e]]++; val[L.eb2[e]]++; }
    for (var it = 0; it < iters; it++) {
      [0.5, -0.53].forEach(function (lam) {
        acc.fill(0);
        for (var e = 0; e < E; e++) {
          var a = L.ea2[e], b = L.eb2[e];
          for (var k = 0; k < 3; k++) { acc[3 * a + k] += pos[3 * b + k]; acc[3 * b + k] += pos[3 * a + k]; }
        }
        for (var i = 0; i < nv; i++) {
          var s = lam * damp[i] / val[i];
          for (var k2 = 0; k2 < 3; k2++) pos[3 * i + k2] += s * (acc[3 * i + k2] - val[i] * pos[3 * i + k2]);
        }
      });
    }
  }
  function Smoother(rig) {
    var damp = new Float32Array(rig.n), hands = [rig.bi.handR, rig.bi.handL];
    for (var i = 0; i < rig.n; i++) {
      var h = 0, hd = 0;
      for (var k = rig.off[i]; k < rig.off[i + 1]; k++) {
        if (hands.indexOf(rig.wi[k]) >= 0) h += rig.ww[k];
        if (rig.wi[k] === rig.bi.head) hd += rig.ww[k];
      }
      // la tête a déjà sa propre finesse : on la lisse peu pour garder le visage et la coupe lisibles
      damp[i] = Math.max(0, 1 - 0.6 * h - 0.6 * hd);
    }
    this.damp = damp;
    this.L1 = buildLevel(rig.faces, rig.n);
    this.L2 = buildLevel(this.L1.faces, this.L1.nvNew);
    // arêtes du maillage final pour le lissage de Taubin
    var L3 = buildLevel(this.L2.faces, this.L2.nvNew);
    this.L2.ea2 = L3.ea; this.L2.eb2 = L3.eb;
    this.faces0 = rig.faces;
  }
  // niveau : 0 low poly, 1 léger, 2 moyen, 3 fort
  Smoother.prototype.apply = function (pos, level) {
    if (!level) return { pos: pos, faces: this.faces0 };
    var r = loopStep(this.L1, pos, this.damp);
    if (level === 1) return { pos: r.pos, faces: this.L1.faces };
    r = loopStep(this.L2, r.pos, r.damp);
    if (level === 3) taubin(this.L2, r.pos, r.damp, 6);
    return { pos: r.pos, faces: this.L2.faces };
  };

  var api = { Smoother: Smoother, Rig: Rig, POSE: POSE, BODY: BODY, SHORT: SHORT, SIZE: SIZE, DEFAULTS: DEFAULTS, NEUTRAL: NEUTRAL, toSTL: toSTL, zip: zip };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.Planche = api;
})(this);
