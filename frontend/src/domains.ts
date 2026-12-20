type Piece = { text: string; changed: boolean };

// Compare labels right to left, keeping every defanged separator intact.
export function compareDomains(a: string, b: string) {
  const result: [Piece[], Piece[]] = [[], []];
  const append = (side: number, text: string, changed: boolean) => {
    if (!text) return;
    const row = result[side];
    const prev = row.at(-1);
    if (prev?.changed === changed) prev.text += text;
    else row.push({ text, changed });
  };
  const left = a.split("[.]"),
    right = b.split("[.]");
  for (let n = Math.max(left.length, right.length); n > 0; n--) {
    const x = left.at(-n) || "",
      y = right.at(-n) || "";
    if (x === y || !x || !y || x.length > 63 || y.length > 63) {
      append(0, x, x !== y);
      append(1, y, x !== y);
    } else {
      const costs = Array.from(
        { length: x.length + 1 },
        () => new Uint8Array(y.length + 1),
      );
      for (let i = x.length; i >= 0; i--)
        for (let j = y.length; j >= 0; j--) {
          costs[i][j] =
            i === x.length
              ? y.length - j
              : j === y.length
                ? x.length - i
                : Math.min(
                    costs[i + 1][j + 1] + Number(x[i] !== y[j]),
                    costs[i + 1][j] + 1,
                    costs[i][j + 1] + 1,
                  );
        }
      let i = 0,
        j = 0;
      while (i < x.length || j < y.length) {
        const changed = x[i] !== y[j];
        if (
          i < x.length &&
          j < y.length &&
          costs[i][j] === costs[i + 1][j + 1] + Number(changed)
        ) {
          append(0, x[i++], changed);
          append(1, y[j++], changed);
        } else if (i < x.length && costs[i][j] === costs[i + 1][j] + 1)
          append(0, x[i++], true);
        else append(1, y[j++], true);
      }
    }
    if (n > 1) {
      if (x) append(0, "[.]", !y);
      if (y) append(1, "[.]", !x);
    }
  }
  return result;
}
