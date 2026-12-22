float4 vs(float2 p:POSITION):SV_POSITION{return float4(p,0,1);}
float4 ps():SV_TARGET{return float4(0,1,0,1);}
