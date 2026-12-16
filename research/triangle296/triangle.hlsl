float4 vs(float4 position : POSITION) : SV_POSITION { return position; }
float4 ps() : SV_TARGET { return float4(0, 1, 0, 1); }
