class FieldMngt:
    """AquaCrop-OSPy's ``FieldMngt``. As there, ``z_bund`` is given in m and held in mm."""

    def __init__(
        self,
        mulches=False,
        bunds=False,
        curve_number_adj=False,
        sr_inhb=False,
        mulch_pct=50,
        f_mulch=0.5,
        z_bund=0,
        bund_water=0,
        curve_number_adj_pct=0,
    ):
        self.mulches = mulches
        self.bunds = bunds
        self.curve_number_adj = curve_number_adj
        self.sr_inhb = sr_inhb
        self.mulch_pct = mulch_pct
        self.f_mulch = f_mulch
        self.z_bund = z_bund * 1000
        self.bund_water = bund_water
        self.curve_number_adj_pct = curve_number_adj_pct
        self._z_bund_m = z_bund

    def _spec(self):
        # The Rust input takes metres and multiplies by 1000 itself; the metres given here
        # are sent back unchanged, since mm / 1000 * 1000 need not give the same last bit.
        if self.z_bund == self._z_bund_m * 1000:
            z_bund = self._z_bund_m
        else:
            z_bund = self.z_bund / 1000
        return {
            "mulches": bool(self.mulches),
            "bunds": bool(self.bunds),
            "curve_number_adj": bool(self.curve_number_adj),
            "sr_inhb": bool(self.sr_inhb),
            "mulch_pct": float(self.mulch_pct),
            "f_mulch": float(self.f_mulch),
            "z_bund": float(z_bund),
            "bund_water": float(self.bund_water),
            "curve_number_adj_pct": float(self.curve_number_adj_pct),
        }
