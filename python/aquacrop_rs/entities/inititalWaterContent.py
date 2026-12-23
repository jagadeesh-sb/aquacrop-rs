class InitialWaterContent:
    """AquaCrop-OSPy's ``InitialWaterContent`` (the module name keeps its spelling).

    wc_type: "Prop" (values "WP", "FC", "SAT"), "Num" (m3/m3) or "Pct" (% of TAW).
    method: "Layer" (one value per soil layer) or "Depth" (interpolated between depths).
    """

    def __init__(self, wc_type="Prop", method="Layer", depth_layer=[1], value=["FC"]):  # noqa: B006
        self.wc_type = wc_type
        self.method = method
        self.depth_layer = depth_layer
        self.value = value

    def _spec(self):
        return {
            "wc_type": self.wc_type,
            "method": self.method,
            "depth_layer": list(self.depth_layer),
            "value": list(self.value),
        }
