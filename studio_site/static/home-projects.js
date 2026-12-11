const media = document.querySelector('.project-showcase-media');

if (media) {
  const canvas = media.querySelector('canvas');
  const context = canvas.getContext('2d');
  if (context) drawFacade(context);

  const showPhoto = visible => media.setAttribute('aria-pressed', String(visible));
  media.addEventListener('pointerenter', event => {
    if (event.pointerType === 'mouse') showPhoto(true);
  });
  media.addEventListener('pointerleave', event => {
    if (event.pointerType === 'mouse') showPhoto(false);
  });
  media.addEventListener('click', () => showPhoto(media.getAttribute('aria-pressed') !== 'true'));
}

function drawFacade(context) {
  context.scale(2, 2);
  context.lineJoin = 'round';
  context.lineCap = 'round';

  function draw(points, stroke, fill, width = 1) {
    context.beginPath();
    context.moveTo(...points[0]);
    for (const point of points.slice(1)) context.lineTo(...point);
    if (fill) {
      context.closePath();
      context.fillStyle = fill;
      context.fill();
    }
    context.lineWidth = width;
    context.strokeStyle = stroke;
    context.stroke();
  }

  function drawPlane(corners, windows, tint) {
    const [topLeft, topRight, bottomRight, bottomLeft] = corners;
    const position = (u, v) => topLeft.map((start, axis) => {
      const top = start + (topRight[axis] - start) * u;
      const bottom = bottomLeft[axis] + (bottomRight[axis] - bottomLeft[axis]) * u;
      return top + (bottom - top) * v;
    });

    draw(corners, '#d0e1ef', tint, 1.15);
    for (const level of [.13, .3, .47, .64, .81]) {
      for (const [left, right] of windows) {
        const middle = (left + right) / 2;
        const sill = level + .12;
        draw([position(left, level), position(right, level), position(right, sill), position(left, sill)],
          '#a8c4da', '#16304e8c', .85);
        draw([position(middle, level), position(middle, sill)], '#b1c9dc9e', null, .7);
        draw([position(left, sill), position(right, sill)], '#e1b67f', null, 1.35);
      }
    }
    for (const u of [.045, .96]) draw([position(u, .025), position(u, .98)], '#90acc486', null, .8);
  }

  draw([[43, 242], [377, 242]], '#a4bbcf8f');
  draw([[57, 230], [57, 71], [65, 71]], '#adc4d783', null, .75);
  draw([[51, 230], [64, 230]], '#e1b67f', null, .8);
  draw([[51, 71], [64, 71]], '#e1b67f', null, .8);

  drawPlane([[74, 86], [224, 40], [224, 211], [74, 216]],
    [[.08, .32], [.4, .64], [.72, .88]], '#7294b12c');
  drawPlane([[224, 40], [348, 83], [348, 215], [224, 211]],
    [[.2, .45], [.54, .76], [.81, .94]], '#6e9bb645');

  draw([[74, 216], [224, 211], [348, 215], [348, 232], [224, 238], [74, 233]], '#c6d7e5', '#1a354e', 1.1);
  draw([[212, 44], [224, 30], [241, 36], [241, 213], [224, 218], [212, 211]], '#e1b67f', '#43627a', 1.3);
  draw([[224, 30], [224, 218]], '#ecd0aa', null, .9);
  draw([[78, 78], [212, 38]], '#e1b67fb0', null, .85);
  draw([[242, 39], [347, 76]], '#a2bdd4b0', null, .85);
}
