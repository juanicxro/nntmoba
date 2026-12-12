#ifndef NNTMOBA_PROJECTION_INCLUDED
#define NNTMOBA_PROJECTION_INCLUDED

// Correct vertical convergence above the playing surface. Each vertical line
// uses its foot's perspective scale in X only. The ground, eye depth and
// vertical field of view keep the camera projection used by ScreenPointToRay.
float3 UprightPosition(float3 world)
{
    if (unity_OrthoParams.w > .5 || world.y <= 0)
        return world;
    float3 right = UNITY_MATRIX_V[0].xyz;
    float3 back = UNITY_MATRIX_V[2].xyz;
    float3 delta = world - GetCameraPositionWS();
    float rise = world.y * back.y;
    float footDepth = rise - dot(delta, back);
    return world - right * (dot(delta, right) * rise / max(.001, footDepth));
}

#endif
