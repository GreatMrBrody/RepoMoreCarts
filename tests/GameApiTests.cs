using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection.Metadata;
using System.Reflection.PortableExecutable;
using Xunit;

namespace BetterCarts.Tests
{
    /// <summary>A fact that needs the installed game (Assembly-CSharp.dll); skipped when the game is not found.</summary>
    public sealed class GameFactAttribute : FactAttribute
    {
        public GameFactAttribute()
        {
            if (GameApi.ManagedPath == null)
                Skip = "R.E.P.O. not installed (set REPO_GAME_PATH)";
        }
    }

    /// <summary>Read-only metadata view of Assembly-CSharp.dll: declared methods (with parameter count) and fields.</summary>
    internal sealed class GameApi : IDisposable
    {
        /// <summary>REPO_Data\Managed: env REPO_GAME_PATH, else the same paths as BetterCarts.csproj. Null without the game.</summary>
        public static string ManagedPath
        {
            get
            {
                string[] candidates =
                {
                    Environment.GetEnvironmentVariable("REPO_GAME_PATH"),
                    @"C:\Data\Steam\steamapps\common\REPO",
                    @"C:\Program Files (x86)\Steam\steamapps\common\REPO",
                };
                foreach (var c in candidates)
                {
                    if (string.IsNullOrEmpty(c)) continue;
                    string managed = Path.Combine(c, "REPO_Data", "Managed");
                    if (File.Exists(Path.Combine(managed, "Assembly-CSharp.dll")))
                        return managed;
                }
                return null;
            }
        }

        private readonly PEReader _pe;
        private readonly MetadataReader _md;
        private readonly Dictionary<string, TypeDefinition> _types = new();

        public GameApi()
        {
            _pe = new PEReader(File.OpenRead(Path.Combine(ManagedPath, "Assembly-CSharp.dll")));
            _md = _pe.GetMetadataReader();
            foreach (var h in _md.TypeDefinitions)
            {
                var t = _md.GetTypeDefinition(h);
                if (t.GetDeclaringType().IsNil && _md.GetString(t.Namespace).Length == 0)
                    _types[_md.GetString(t.Name)] = t;
            }
        }

        public void Dispose() => _pe.Dispose();

        public bool HasType(string name) => _types.ContainsKey(name);

        /// <summary>Parameter counts of the methods called <paramref name="method"/> that the type declares itself.</summary>
        public List<int> Methods(string type, string method)
        {
            var result = new List<int>();
            if (!_types.TryGetValue(type, out var t)) return result;
            foreach (var mh in t.GetMethods())
            {
                var m = _md.GetMethodDefinition(mh);
                if (_md.GetString(m.Name) != method) continue;
                var blob = _md.GetBlobReader(m.Signature);
                if (blob.ReadSignatureHeader().IsGeneric) blob.ReadCompressedInteger();
                result.Add(blob.ReadCompressedInteger());
            }
            return result;
        }

        public bool HasField(string type, string field)
        {
            if (!_types.TryGetValue(type, out var t)) return false;
            foreach (var fh in t.GetFields())
                if (_md.GetString(_md.GetFieldDefinition(fh).Name) == field)
                    return true;
            return false;
        }
    }

    /// <summary>
    /// The game members the mod patches or relies on still exist (run after every game update). Harmony finds a patch
    /// target by name; with an overload added the attribute would become ambiguous, so the counts are pinned too.
    /// </summary>
    public class GameApiTests
    {
        [GameFact]
        public void Patched_methods_exist_once()
        {
            using var game = new GameApi();
            Assert.Equal(new[] { 0 }, game.Methods("StatsManager", "RunStartStats"));
            Assert.Equal(new[] { 2 }, game.Methods("StatsManager", "LoadGame"));
            Assert.Equal(new[] { 0 }, game.Methods("PhysGrabObjectComponentInsideBoxChecker", "Start"));
            Assert.Equal(new[] { 1 }, game.Methods("ValueScreen", "UpdateValue"));
            Assert.Equal(new[] { 1 }, game.Methods("ItemValuableBox", "OnObjectsFound"));
            Assert.Equal(new[] { 2 }, game.Methods("ItemValuableBox", "ScreenMessageLocal"));
        }

        [GameFact]
        public void Fields_used_by_the_patches_exist()
        {
            using var game = new GameApi();
            Assert.True(game.HasField("StatsManager", "itemsPurchased"));
            Assert.True(game.HasField("StatsManager", "itemsPurchasedTotal"));
            Assert.True(game.HasField("StatsManager", "runStats"));
            Assert.True(game.HasField("PhysGrabObjectComponentInsideBoxChecker", "cachedTypes"));
            Assert.True(game.HasType("EnemyValuable"));
            Assert.True(game.HasField("ItemValuableBox", "validObjectsInBox"));
            Assert.True(game.HasField("ItemValuableBox", "tooFullOffenders"));
            Assert.True(game.HasField("ValueScreen", "displayText"));
            Assert.True(game.HasField("ValueScreen", "resetText"));
            Assert.True(game.HasField("RoomVolumeCheck", "currentSize"));
            Assert.True(game.HasField("RoomVolumeCheck", "CheckPosition"));
            Assert.True(game.HasField("RoomVolume", "Extraction"));
            Assert.True(game.HasField("ItemEquippable", "currentState"));   // MOBILE GRAVE candle light off in the inventory
        }
    }
}
