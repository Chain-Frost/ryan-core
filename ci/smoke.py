from ryan_core.functions.engineering_units import convert_value

if convert_value(2500, "L", "m³") != 2.5:
    message = "Base API check failed"
    raise SystemExit(message)
