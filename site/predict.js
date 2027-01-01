/** Runs the model in the browser. The maths matches rank() in model.py. */

const CLOSE = 2; // within 2 spreads of the crop's average: fine, allowing for reading errors
const TOO_FAR = 3; // one condition beyond 3 spreads rules the crop out

/**
 * @param model contents of model.json
 * @param values one number per feature, or null when it was not measured
 */
export function recommend(model, values) {
  const used = values.map((v, i) => (v === null ? -1 : i)).filter((i) => i >= 0);

  const ranked = model.crops.map((crop, c) => {
    let distance = 0;
    const checks = used.map((i) => {
      const z = (values[i] - model.mean[c][i]) / model.sd[c][i];
      distance += 0.5 * z * z + Math.log(model.sd[c][i]);
      const inRange = values[i] >= model.low[c][i] && values[i] <= model.high[c][i];
      const status = inRange ? "suits" : Math.abs(z) <= CLOSE ? "close" : "off";
      return { feature: i, z, status };
    });
    const suitable = checks.every((k) => Math.abs(k.z) <= TOO_FAR);
    return { crop, index: c, distance, checks, suitable };
  });
  ranked.sort((a, b) => a.distance - b.distance);

  const outside = used.filter((i) => values[i] < model.min[i] || values[i] > model.max[i]);
  return { top: ranked.slice(0, 3), outside, reliable: outside.length === 0 && ranked[0].suitable };
}
