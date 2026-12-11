namespace NntMoba.Simulation
{
    public static class Arena
    {
        public const float HalfWidth = 8f;
        public const float HalfDepth = 4f;
        public const float MovementSpeed = 4f;

        public static bool Contains(float x, float z)
        {
            return x >= -HalfWidth && x <= HalfWidth && z >= -HalfDepth && z <= HalfDepth;
        }
    }
}
