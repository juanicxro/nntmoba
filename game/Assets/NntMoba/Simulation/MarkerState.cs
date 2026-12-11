namespace NntMoba.Simulation
{
    public sealed class MarkerState
    {
        public ArenaPoint Position { get; private set; }
        public ArenaPoint Destination { get; private set; }

        public MarkerState(ArenaPoint spawn)
        {
            Position = spawn;
            Destination = spawn;
        }
    }
}
