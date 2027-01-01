/** Runs the soil test model in the browser. The maths matches rank() in soil_model.py. */

const CLOSE = 2; // within 2 spreads of the crop's average: fine, allowing for reading errors
const TOO_FAR = 3; // one condition beyond 3 spreads rules the crop out

/**
 * @param model contents of soil-model.json
 * @param values one number per feature
 */
export function recommend(model, values) {
  const ranked = model.crops.map((crop, c) => {
    let distance = 0;
    const checks = values.map((value, i) => {
      const z = (value - model.mean[c][i]) / model.sd[c][i];
      distance += 0.5 * z * z + Math.log(model.sd[c][i]);
      const inRange = value >= model.low[c][i] && value <= model.high[c][i];
      const status = inRange ? "suits" : Math.abs(z) <= CLOSE ? "close" : "off";
      return { feature: i, z, status };
    });
    const suitable = checks.every((k) => Math.abs(k.z) <= TOO_FAR);
    return { crop, index: c, distance, checks, suitable };
  });
  ranked.sort((a, b) => a.distance - b.distance);

  const outside = values.map((_, i) => i).filter((i) => values[i] < model.min[i] || values[i] > model.max[i]);
  return { top: ranked.slice(0, 3), outside, reliable: outside.length === 0 && ranked[0].suitable };
}
