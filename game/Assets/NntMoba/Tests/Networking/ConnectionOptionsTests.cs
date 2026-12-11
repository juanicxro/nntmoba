using System;
using NUnit.Framework;

namespace NntMoba.Networking.Tests
{
    public class ConnectionOptionsTests
    {
        [TestCase(true, SessionRole.Server)]
        [TestCase(false, SessionRole.Offline)]
        public void OnlyDedicatedBuildsListenByDefault(bool dedicated, SessionRole role)
        {
            var options = ConnectionOptions.Parse(new[] { "-batchmode", "-nographics" }, dedicated);
            Assert.That(options.Role, Is.EqualTo(role));
            Assert.That(options.Address, Is.EqualTo("127.0.0.1"));
            Assert.That(options.Port, Is.EqualTo(7777));
        }

        [TestCase("-mobaServer -mobaBind 192.168.0.5 -mobaPort 9000", SessionRole.Server)]
        [TestCase("-mobaPort 9000 -mobaConnect 192.168.0.5", SessionRole.Client)]
        public void ConfiguresEndpoint(string arguments, SessionRole role)
        {
            var options = ConnectionOptions.Parse(arguments.Split(' '), false);
            Assert.That(options.Role, Is.EqualTo(role));
            Assert.That(options.Address, Is.EqualTo("192.168.0.5"));
            Assert.That(options.Port, Is.EqualTo(9000));
        }

        [TestCase("-mobaConnect")]
        [TestCase("-mobaBind 127.0.0.1")]
        [TestCase("-mobaConnect 0.0.0.0")]
        [TestCase("-mobaConnect 127.1")]
        [TestCase("-mobaConnect 127.0.0.1 -mobaServer")]
        [TestCase("-mobaPort")]
        [TestCase("-mobaPort 0")]
        [TestCase("-mobaPort 65536")]
        [TestCase("-mobaPort abc")]
        public void RejectsInvalidConfiguration(string arguments)
        {
            Assert.Throws<ArgumentException>(() => ConnectionOptions.Parse(arguments.Split(' '), false));
        }

        [Test]
        public void DedicatedServerCannotBecomeAClient()
        {
            Assert.Throws<ArgumentException>(() =>
                ConnectionOptions.Parse(new[] { "-mobaConnect", "127.0.0.1" }, true));
        }
    }
}
