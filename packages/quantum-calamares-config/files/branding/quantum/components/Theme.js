// SPDX-License-Identifier: GPL-3.0-or-later
.pragma library

const az = "#A9CCF7";
const az2 = "#8DB9F2";
const az3 = "#D7E7FB";
const card = "#EEF5FE";
const selected = "#F4F8FF";
const ink = "#16213A";
const muted = "#5D6B85";
const accent = "#3A6DB5";
const error = "#A94D54";

function inset(width) {
    return Math.min(90, Math.max(20, width * 0.065));
}

function enter(ms, index) {
    const t = Math.max(0, Math.min(1, (ms - index * 70) / 500));
    return 1 - Math.pow(1 - t, 3);
}

function star(ctx, radius) {
    const inner = radius * 0.12;
    ctx.beginPath();
    ctx.moveTo(0, -radius);
    ctx.quadraticCurveTo(inner, -inner, radius, 0);
    ctx.quadraticCurveTo(inner, inner, 0, radius);
    ctx.quadraticCurveTo(-inner, inner, -radius, 0);
    ctx.quadraticCurveTo(-inner, -inner, 0, -radius);
    ctx.closePath();
}
