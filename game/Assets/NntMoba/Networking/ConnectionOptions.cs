using System;
using System.Globalization;
using System.Net;
using System.Net.Sockets;

namespace NntMoba.Networking
{
    public enum SessionRole { Offline, Server, Client }

    public sealed class ConnectionOptions
    {
        public const ushort DefaultPort = 7777;
        public SessionRole Role { get; private set; }
        public string Address { get; private set; } = "127.0.0.1";
        public ushort Port { get; private set; } = DefaultPort;

        private ConnectionOptions() { }

        public static ConnectionOptions Parse(string[] args, bool dedicated)
        {
            var options = new ConnectionOptions();
            bool server = dedicated, connect = false, bind = false;
            for (int i = 0; i < args.Length; i++)
            {
                switch (args[i])
                {
                    case "-mobaServer":
                        server = true;
                        break;
                    case "-mobaBind":
                    case "-mobaConnect":
                        bool binding = args[i] == "-mobaBind";
                        bind |= binding;
                        connect |= !binding;
                        if (++i == args.Length || !IPAddress.TryParse(args[i], out var ip) ||
                            ip.AddressFamily != AddressFamily.InterNetwork || ip.ToString() != args[i] ||
                            (!binding && ip.Equals(IPAddress.Any)))
                            throw new ArgumentException("Informe um endereço IPv4 válido.");
                        options.Address = ip.ToString();
                        break;
                    case "-mobaPort":
                        if (++i == args.Length || !ushort.TryParse(args[i], NumberStyles.None,
                            CultureInfo.InvariantCulture, out ushort port) || port == 0)
                            throw new ArgumentException("A porta deve estar entre 1 e 65535.");
                        options.Port = port;
                        break;
                }
            }

            if ((server && connect) || (bind && !server))
                throw new ArgumentException("Use -mobaServer com -mobaBind ou -mobaConnect sozinho.");

            options.Role = server ? SessionRole.Server : connect ? SessionRole.Client : SessionRole.Offline;
            return options;
        }
    }
}
