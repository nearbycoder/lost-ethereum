using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;
using UnityEngine.TextCore;
using UnityEngine.TextCore.Text;
using Object = UnityEngine.Object;
using SpriteAsset = UnityEngine.TextCore.Text.SpriteAsset;

namespace LostEth.EditorTools
{
    /// <summary>
    /// Rebuilds everything derived from the Blender export: import settings, materials, piece meshes, prefabs and the
    /// one scene. Run from the Lost menu, or headless with -executeMethod LostEth.EditorTools.LostBuild.All
    /// </summary>
    public static class LostBuild
    {
        public const string ScenePath = "Assets/Scenes/Main.unity";
        static readonly Dictionary<string, Material> mats = new Dictionary<string, Material>();

        [MenuItem("Lost/1. Reimport assets")]
        public static void Assets()
        {
            Textures();
            Materials();
            Models();
            Pieces();
            Prefabs();
            ButtonPictures();
            AssetDatabase.SaveAssets();
            Debug.Log("LOST assets done");
        }
        [Serializable]
        class Sheet
        {
            [Serializable]
            public class R
            {
                public string name;
                public int x, y, w, h;
            }
            public R[] rects;
        }
        /// <summary>Lets text show pictures of controller buttons and the mouse, drawn by blender/buttons.py.</summary>
        static void ButtonPictures()
        {
            const string png = "Assets/UI/Buttons.png", at = "Assets/UI/Buttons.asset", st = "Assets/UI/Text.asset";
            var im = (TextureImporter)AssetImporter.GetAtPath(png);
            im.alphaIsTransparency = im.mipmapEnabled = true;
            im.wrapMode = TextureWrapMode.Clamp;
            im.npotScale = TextureImporterNPOTScale.None;
            im.textureCompression = TextureImporterCompression.Uncompressed;
            im.maxTextureSize = 2048;
            im.SaveAndReimport();
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(png);
            var a = AssetDatabase.LoadAssetAtPath<SpriteAsset>(at);
            if (!a)
            {
                a = ScriptableObject.CreateInstance<SpriteAsset>();
                AssetDatabase.CreateAsset(a, at);
            }
            void Set(string n, object v)
            {
                const BindingFlags F = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
                for (var t = typeof(SpriteAsset); t != null; t = t.BaseType)
                    if (t.GetProperty(n, F | BindingFlags.DeclaredOnly) is PropertyInfo p && p.GetSetMethod(true) != null)
                    {
                        p.GetSetMethod(true).Invoke(a, new[] { v });
                        return;
                    }
                throw new Exception("no setter " + n);
            }
            var face = new FaceInfo { pointSize = 86, scale = 1, lineHeight = 100, ascentLine = 80, descentLine = -24, capLine = 58, baseline = 0 };
            var glyphs = new List<SpriteGlyph>();
            var chars = new List<SpriteCharacter>();
            foreach (var r in JsonUtility.FromJson<Sheet>(File.ReadAllText("Assets/UI/Buttons.json")).rects)
            {
                var g = new SpriteGlyph((uint)glyphs.Count, new GlyphMetrics(r.w, r.h, 7, 95, r.w + 14), new GlyphRect(r.x, r.y, r.w, r.h), 1, 0);
                glyphs.Add(g);
                chars.Add(new SpriteCharacter(0xFFFE, g) { name = r.name, scale = 1 });
            }
            Set("version", "1.1.0");
            Set("faceInfo", face);
            Set("spriteSheet", tex);
            Set("spriteGlyphTable", glyphs);
            Set("spriteCharacterTable", chars);
            var m = AssetDatabase.LoadAllAssetsAtPath(at).OfType<Material>().FirstOrDefault();
            if (!m)
            {
                m = new Material(Shader.Find("Text/Sprite") ? Shader.Find("Text/Sprite") : Shader.Find("Hidden/TextCore/Sprite")) { name = "Buttons" };
                AssetDatabase.AddObjectToAsset(m, a);
            }
            m.SetTexture("_MainTex", tex);
            Set("material", m);
            a.UpdateLookupTables();
            EditorUtility.SetDirty(a);
            var s = AssetDatabase.LoadAssetAtPath<PanelTextSettings>(st);
            if (s)
            {
                s.defaultSpriteAsset = a;
                EditorUtility.SetDirty(s);
            }
        }

        [MenuItem("Lost/2. Rebuild scene")]
        public static void Scene()
        {
            Textures();
            Materials();
            BuildScene();
            Debug.Log("LOST scene done");
        }
        [MenuItem("Lost/Everything")]
        public static void All()
        {
            Assets();
            BuildScene();
            Debug.Log("LOST all done");
        }

        // ---- players -----------------------------------------------------------------------------
        [MenuItem("Lost/3. Build/Mac")]
        public static void Mac() => Player(BuildTarget.StandaloneOSX, "Lost Ethereum.app");
        [MenuItem("Lost/3. Build/Windows")]
        public static void Windows() => Player(BuildTarget.StandaloneWindows64, "Windows/Lost Ethereum.exe");
        [MenuItem("Lost/3. Build/Linux")]
        public static void Linux() => Player(BuildTarget.StandaloneLinux64, "Linux/LostEthereum.x86_64");
        [MenuItem("Lost/3. Build/Web")]
        public static void Web()
        {
            PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Brotli;
            PlayerSettings.WebGL.decompressionFallback = true;
            PlayerSettings.WebGL.template = "PROJECT:Lost";
            Player(BuildTarget.WebGL, "Web");
        }
        /// <summary>
        /// A sideloadable APK for 64-bit Android phones and tablets. Signed with the release key named by LOST_KEYSTORE,
        /// LOST_KEYSTORE_PASS and LOST_KEY_ALIAS when they are set, so updates install over each other; otherwise Unity's
        /// debug key.
        /// </summary>
        [MenuItem("Lost/3. Build/Android")]
        public static void Android()
        {
            var nt = NamedBuildTarget.Android;
            PlayerSettings.SetScriptingBackend(nt, ScriptingImplementation.IL2CPP);
            PlayerSettings.SetApplicationIdentifier(nt, "com.nearbycoder.lostethereum");
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel28;
            PlayerSettings.Android.bundleVersionCode = Math.Max(1, PlayerSettings.Android.bundleVersionCode);
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.Vulkan, GraphicsDeviceType.OpenGLES3 });
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.AutoRotation;
            PlayerSettings.allowedAutorotateToPortrait = PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;
            PlayerSettings.allowedAutorotateToLandscapeLeft = PlayerSettings.allowedAutorotateToLandscapeRight = true;
            PlayerSettings.Android.renderOutsideSafeArea = true;
            EditorUserBuildSettings.buildAppBundle = false;
            string ks = Environment.GetEnvironmentVariable("LOST_KEYSTORE");
            PlayerSettings.Android.useCustomKeystore = !string.IsNullOrEmpty(ks) && File.Exists(ks);
            if (PlayerSettings.Android.useCustomKeystore)
            {
                PlayerSettings.Android.keystoreName = ks;
                PlayerSettings.Android.keystorePass = PlayerSettings.Android.keyaliasPass = Environment.GetEnvironmentVariable("LOST_KEYSTORE_PASS");
                PlayerSettings.Android.keyaliasName = Environment.GetEnvironmentVariable("LOST_KEY_ALIAS") ?? "lost";
            }
            Player(BuildTarget.Android, "LostEthereum.apk");
            // never leave the password in ProjectSettings
            PlayerSettings.Android.useCustomKeystore = false;
            PlayerSettings.Android.keystoreName = PlayerSettings.Android.keystorePass = PlayerSettings.Android.keyaliasName = PlayerSettings.Android.keyaliasPass = "";
            AssetDatabase.SaveAssets();
        }
        static string Out(string name) =>
            Path.Combine(Environment.GetEnvironmentVariable("LOST_OUT") ?? Path.GetFullPath(Path.Combine(Application.dataPath, "../../build")), name);
        static void Player(BuildTarget t, string name)
        {
            var group = BuildPipeline.GetBuildTargetGroup(t);
            if (group == BuildTargetGroup.Standalone) PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x);
            string path = Out(name);
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { ScenePath }, locationPathName = path, target = t, targetGroup = group });
            Debug.Log($"LOST build {t} {r.summary.result} {r.summary.totalSize / 1048576} MB, {r.summary.totalErrors} errors");
            if (r.summary.result != BuildResult.Succeeded && Application.isBatchMode) EditorApplication.Exit(3);
        }

        // ---- import ------------------------------------------------------------------------------
        static void Textures()
        {
            void T(string p, Action<TextureImporter> f)
            {
                var t = (TextureImporter)AssetImporter.GetAtPath(p);
                if (t == null) return;
                string was = EditorJsonUtility.ToJson(t);
                f(t);
                if (EditorJsonUtility.ToJson(t) != was) t.SaveAndReimport();
            }
            foreach (var f in Directory.GetFiles("Assets/Textures", "*.png"))
                T(f, t =>
                     {
                         string n = Path.GetFileNameWithoutExtension(f);
                         bool sprite = n.StartsWith("P_");
                         t.sRGBTexture = sprite || n == "Junk";
                         t.alphaIsTransparency = sprite;
                         t.wrapMode = sprite ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
                         t.mipmapEnabled = true;
                         t.anisoLevel = 8;
                         t.maxTextureSize = 1024;
                         t.textureCompression = n == "Noise" ? TextureImporterCompression.Uncompressed : TextureImporterCompression.CompressedHQ;
                     });
            foreach (var dir in new[] { "Assets/UI/Art", "Assets/Resources/Icons" })
                if (Directory.Exists(dir))
                    foreach (var f in Directory.GetFiles(dir, "*.png"))
                        T(f, t =>
                             {
                                 t.mipmapEnabled = dir.Contains("Icons");
                                 t.alphaIsTransparency = true;
                                 t.wrapMode = f.Contains("pattern") ? TextureWrapMode.Repeat : TextureWrapMode.Clamp;
                                 t.npotScale = TextureImporterNPOTScale.None;
                                 t.textureCompression = TextureImporterCompression.Uncompressed;
                             });
        }
        static Texture2D Tex(string n) => AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/" + n + ".png");
        static Material M(string name, string shader, Action<Material> f = null)
        {
            string p = $"Assets/Resources/Mats/{name}.mat";
            var sh = Shader.Find(shader);
            if (!sh) throw new Exception("LOST no shader " + shader);
            var m = AssetDatabase.LoadAssetAtPath<Material>(p);
            if (!m)
            {
                Directory.CreateDirectory("Assets/Resources/Mats");
                m = new Material(sh);
                AssetDatabase.CreateAsset(m, p);
            }
            m.shader = sh;
            m.enableInstancing = shader != "Lost/Heap";
            f?.Invoke(m);
            EditorUtility.SetDirty(m);
            mats[name] = m;
            return m;
        }
        static void Materials()
        {
            var grime = Tex("Textures/Grime");
            M("Prop", "Lost/Prop", m => m.SetTexture("_Grime", grime));
            M("PropTwoSided", "Lost/Prop", m =>
                                     {
                                         m.SetTexture("_Grime", grime);
                                         m.SetFloat("_Cull", 0);
                                     });
            M("Heap", "Lost/Heap", m => m.SetTexture("_Grime", grime));
            M("Ground", "Lost/Ground", m =>
                                 {
                                     m.SetTexture("_Junk", Tex("Textures/Junk"));
                                     m.SetFloat("_Scale", .22f);
                                 });
            M("Sky", "Lost/Sky", m =>
                           {
                               m.SetColor("_Top", new Color(.13f, .13f, .40f));
                               m.SetColor("_Mid", new Color(.44f, .32f, .70f));
                               m.SetColor("_Hor", new Color(1f, .62f, .44f));
                               m.SetColor("_Cloud", new Color(1f, .70f, .62f));
                               m.SetColor("_Shade", new Color(.46f, .34f, .58f));
                           });
            M("Water", "Lost/Water");
            M("Glass", "Lost/Glass");
            M("Monitor", "Lost/Monitor");
            M("Face", "Lost/Screen", m => m.SetFloat("_Mood", 1));
            M("BlackHole", "Lost/FX", m =>
                                {
                                    m.SetTexture("_MainTex", Tex("Textures/P_Disc"));
                                    m.SetColor("_Tint", Color.black);
                                    m.SetFloat("_Src", 5);
                                    m.SetFloat("_Dst", 10);
                                });
            void Fx(string n, string tex, bool add, float boost, Color? tint = null) => M(n, "Lost/FX", m =>
                                                                                         {
                                                                                             if (tex != null) m.SetTexture("_MainTex", Tex("Textures/" + tex));
                                                                                             m.SetFloat("_Boost", boost);
                                                                                             m.SetFloat("_Src", 5);
                                                                                             m.SetFloat("_Dst", add ? 1 : 10);
                                                                                             m.SetFloat("_Soft", n == "FX_Puff" || n == "FX_Smoke" ? .7f : 0);
                                                                                             m.SetColor("_Tint", tint ?? Color.white);
                                                                                         });
            Fx("FX_Puff", "P_Puff", false, 1);
            Fx("FX_Smoke", "P_Puff", false, 1);
            Fx("FX_Star", "P_Star", true, 1.6f);
            Fx("FX_Spark", "P_Spark", true, 2.2f);
            Fx("FX_Flame", "P_Flame", true, 1.8f);
            Fx("FX_Coin", "P_Disc", false, 1.2f);
            Fx("FX_Shard", "P_Shard", false, 1);
            Fx("FX_Glow", "P_Soft", true, 2);
            Fx("FX_Line", null, true, 2);
            Fx("FX_Ring", "P_Soft", true, 2.5f, new Color(.6f, .5f, 1, 1));
            Fx("FX_Beam", "P_Soft", true, 2);
            Fx("FX_Bolt", "P_Soft", true, 2.4f);
            AssetDatabase.SaveAssets();
        }
        static void Models()
        {
            foreach (var f in Directory.GetFiles("Assets/Models", "*.fbx", SearchOption.AllDirectories))
            {
                var im = (ModelImporter)AssetImporter.GetAtPath(f);
                im.importAnimation = false;
                im.animationType = ModelImporterAnimationType.None;
                im.importCameras = im.importLights = false;
                im.importNormals = ModelImporterNormals.Import;
                im.importTangents = ModelImporterTangents.None;
                im.isReadable = true;
                im.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
                im.meshCompression = ModelImporterMeshCompression.Off;
                im.addCollider = false;
                im.SaveAndReimport();
            }
        }
        /// <summary>The meshes the heap draws in their thousands, one per kind of piece, saved where the game can load them.</summary>
        static void Pieces()
        {
            Directory.CreateDirectory("Assets/Resources/Pieces");
            foreach (var dir in new[] { "Assets/Models/Trash", "Assets/Models/Props" })
                foreach (var f in Directory.GetFiles(dir, "*.fbx"))
                {
                    var src = AssetDatabase.LoadAllAssetsAtPath(f).OfType<Mesh>().FirstOrDefault();
                    if (!src) continue;
                    string p = $"Assets/Resources/Pieces/{Path.GetFileNameWithoutExtension(f)}.asset";
                    var m = AssetDatabase.LoadAssetAtPath<Mesh>(p);
                    if (!m)
                    {
                        m = Object.Instantiate(src);
                        AssetDatabase.CreateAsset(m, p);
                    }
                    else EditorUtility.CopySerialized(src, m);
                    m.name = Path.GetFileNameWithoutExtension(f);
                    m.UploadMeshData(false);
                    EditorUtility.SetDirty(m);
                    Lods(m, p);
                }
        }
        /// <summary>
        /// The heap draws tens of thousands of pieces beyond arm's reach. Those use simplified copies of each mesh cut by
        /// Unity's mesh LOD generator: half the triangles past 16 m, a fifth past 34 m.
        /// </summary>
        static void Lods(Mesh src, string path)
        {
            var tmp = Object.Instantiate(src);
            MeshLodUtility.GenerateMeshLods(tmp, 6);
            int full = (int)src.GetIndexCount(0);
            foreach (var (suffix, frac) in new[] { ("_mid", 2), ("_far", 5) })
            {
                int want = Mathf.Max(150, full / frac);
                int[] idx = src.GetIndices(0);
                for (int l = 1; l < tmp.lodCount; l++)
                {
                    var r = tmp.GetIndices(0, l);
                    if (Mathf.Abs(r.Length - want) < Mathf.Abs(idx.Length - want)) idx = r;
                }
                var lod = Object.Instantiate(src);
                lod.SetIndices(idx, MeshTopology.Triangles, 0);
                lod.name = src.name + suffix;
                string lp = path.Replace(".asset", suffix + ".asset");
                if (AssetDatabase.LoadAssetAtPath<Mesh>(lp)) AssetDatabase.DeleteAsset(lp);
                AssetDatabase.CreateAsset(lod, lp);
            }
            Object.DestroyImmediate(tmp);
        }
        /// <summary>Things spawned at run time: the tools in your hands, drones and miners.</summary>
        static void Prefabs()
        {
            Directory.CreateDirectory("Assets/Resources/Prefabs");
            foreach (var f in Directory.GetFiles("Assets/Models/Tools", "*.fbx").Concat(new[] { "Assets/Models/Actors/Drone.fbx", "Assets/Models/Actors/Miner.fbx" }))
            {
                var src = AssetDatabase.LoadAssetAtPath<GameObject>(f);
                if (!src) continue;
                var go = (GameObject)PrefabUtility.InstantiatePrefab(src);
                PrefabUtility.UnpackPrefabInstance(go, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
                PrefabUtility.SaveAsPrefabAsset(go, $"Assets/Resources/Prefabs/{src.name}.prefab");
                Object.DestroyImmediate(go);
            }
        }

        // ---- the scene ---------------------------------------------------------------------------
        static readonly Dictionary<string, GameObject> models = new Dictionary<string, GameObject>();
        static GameObject Model(string n)
        {
            if (models.TryGetValue(n, out var g)) return g;
            var p = Directory.GetFiles("Assets/Models", n + ".fbx", SearchOption.AllDirectories).FirstOrDefault();
            if (p == null) throw new Exception("LOST no model " + n);
            return models[n] = AssetDatabase.LoadAssetAtPath<GameObject>(p);
        }
        static GameObject Put(string m, Transform parent, Vector3 p, float yaw = 0, float s = 1)
        {
            var g = (GameObject)PrefabUtility.InstantiatePrefab(Model(m), parent);
            g.transform.SetPositionAndRotation(p, Quaternion.Euler(0, yaw, 0));
            g.transform.localScale = Vector3.one * s;
            return g;
        }
        static Transform Child(GameObject g, string n) => g.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == n);
        static void Static(GameObject g, int layer = 11, bool solid = true)
        {
            foreach (var t in g.GetComponentsInChildren<Transform>(true))
            {
                t.gameObject.layer = layer;
                GameObjectUtility.SetStaticEditorFlags(t.gameObject, StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccluderStatic | StaticEditorFlags.OccludeeStatic);
            }
            if (!solid) return;
            foreach (var mf in g.GetComponentsInChildren<MeshFilter>(true))
            {
                if (!mf.sharedMesh || mf.sharedMesh.vertexCount == 0) continue;
                var mc = mf.gameObject.AddComponent<MeshCollider>();
                mc.sharedMesh = mf.sharedMesh;
            }
        }
        static BoxCollider Box(GameObject g, Vector3 c, Vector3 size, bool trigger = false)
        {
            var b = g.AddComponent<BoxCollider>();
            b.center = c;
            b.size = size;
            b.isTrigger = trigger;
            return b;
        }
        static Light Lamp(Transform parent, Vector3 at, Color c, float power, float range, bool shadows = false)
        {
            var l = new GameObject("Light").AddComponent<Light>();
            l.transform.parent = parent;
            l.transform.localPosition = at;
            l.type = LightType.Point;
            l.color = c;
            l.intensity = power;
            l.range = range;
            l.shadows = shadows ? LightShadows.Soft : LightShadows.None;
            return l;
        }
        /// <summary>A flat rectangle with a colour in its vertices, for the ground around the pit and the sea.</summary>
        static Mesh Quad(string name, Vector2 a, Vector2 b, float y, Color c, int n = 1)
        {
            var path = $"Assets/Resources/World/{name}.asset";
            Directory.CreateDirectory("Assets/Resources/World");
            var m = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (!m)
            {
                m = new Mesh();
                AssetDatabase.CreateAsset(m, path);
            }
            m.Clear();
            var v = new List<Vector3>();
            var cols = new List<Color>();
            var uv = new List<Vector2>();
            var tr = new List<int>();
            for (int z = 0; z <= n; z++)
                for (int x = 0; x <= n; x++)
                {
                    var p = new Vector3(Mathf.Lerp(a.x, b.x, x / (float)n), y, Mathf.Lerp(a.y, b.y, z / (float)n));
                    v.Add(p);
                    cols.Add(c);
                    uv.Add(new Vector2(p.x, p.z));
                }
            for (int z = 0; z < n; z++)
                for (int x = 0; x < n; x++)
                {
                    int i = x + z * (n + 1);
                    tr.AddRange(new[] { i, i + n + 1, i + 1, i + 1, i + n + 1, i + n + 2 });
                }
            m.SetVertices(v);
            m.SetColors(cols);
            m.SetUVs(0, uv);
            m.SetTriangles(tr, 0);
            m.RecalculateNormals();
            m.RecalculateBounds();
            EditorUtility.SetDirty(m);
            return m;
        }
        static GameObject Flat(string name, Transform parent, Mesh mesh, Material mat, bool solid)
        {
            var g = new GameObject(name);
            g.transform.parent = parent;
            g.AddComponent<MeshFilter>().sharedMesh = mesh;
            g.AddComponent<MeshRenderer>().sharedMaterial = mat;
            if (solid) g.AddComponent<MeshCollider>().sharedMesh = mesh;
            g.layer = 11;
            return g;
        }

        static void BuildScene()
        {
            Directory.CreateDirectory("Assets/Scenes");
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            models.Clear();

            // light and air
            var sunGo = new GameObject("Sun");
            var sun = sunGo.AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.color = new Color(1f, .74f, .52f);
            sun.intensity = 1.6f;
            sun.shadows = LightShadows.Soft;
            sun.shadowStrength = .85f;
            sun.shadowBias = .04f;
            sun.shadowNormalBias = .4f;
            sunGo.transform.rotation = Quaternion.Euler(19, 35, 0);
            RenderSettings.sun = sun;
            RenderSettings.skybox = mats["Sky"];
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.fogDensity = .0045f;
            RenderSettings.fogColor = new Color(.80f, .58f, .54f);
            var vol = new GameObject("Post").AddComponent<Volume>();
            vol.isGlobal = true;
            vol.sharedProfile = Profile();

            // the game
            var game = new GameObject("Game");
            game.AddComponent<Game>();
            var heapGo = new GameObject("Heap");
            heapGo.transform.parent = game.transform;
            var heap = heapGo.AddComponent<Heap>();
            heap.PieceMat = mats["Heap"];
            heap.GroundMat = mats["Ground"];
            var looseGo = new GameObject("Loose");
            looseGo.transform.parent = game.transform;
            looseGo.AddComponent<Loose>().Mat = mats["Prop"];
            game.AddComponent<Sfx>();
            game.AddComponent<Fx>();
            game.AddComponent<Cine>();
            game.AddComponent<Tips>();
            game.AddComponent<Shop>();
            game.AddComponent<Factory>();
            var env = game.AddComponent<Env>();
            env.sun = sun;
            env.noise = Tex("Textures/Noise");
            env.volume = vol;
            game.AddComponent<Boot>();
            game.AddComponent<AutoTest>();

            var ui = new GameObject("UI");
            var doc = ui.AddComponent<UIDocument>();
            doc.panelSettings = AssetDatabase.LoadAssetAtPath<PanelSettings>("Assets/UI/Panel.asset");
            ui.AddComponent<Hud>();
            ui.AddComponent<Menus>();

            // the player
            var pl = new GameObject("Player");
            pl.AddComponent<CharacterController>();
            var player = pl.AddComponent<Player>();
            var head = new GameObject("Head").transform;
            head.parent = pl.transform;
            head.localPosition = Vector3.up * LostEth.Player.Eye;
            var camGo = new GameObject("Camera");
            camGo.tag = "MainCamera";
            camGo.transform.parent = head;
            var cam = camGo.AddComponent<Camera>();
            cam.nearClipPlane = .05f;
            cam.farClipPlane = 900;
            cam.fieldOfView = 75;
            var cd = camGo.AddComponent<UniversalAdditionalCameraData>();
            cd.renderPostProcessing = true;
            cd.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing;
            cd.antialiasingQuality = AntialiasingQuality.High;
            camGo.AddComponent<AudioListener>();
            var lamp = new GameObject("Lamp").AddComponent<Light>();
            lamp.transform.parent = camGo.transform;
            lamp.transform.localPosition = new Vector3(.2f, .1f, 0);
            lamp.type = LightType.Spot;
            lamp.spotAngle = 70;
            lamp.innerSpotAngle = 30;
            lamp.color = new Color(1, .93f, .8f);
            lamp.intensity = 3;
            lamp.range = 14;
            lamp.shadows = LightShadows.None;
            lamp.enabled = false;
            player.Cam = cam;
            player.Head = head;
            player.Lamp = lamp;
            var tools = pl.AddComponent<Tools>();
            tools.pl = player;
            var rope = new GameObject("Rope").AddComponent<LineRenderer>();
            rope.transform.parent = pl.transform;
            rope.positionCount = 2;
            rope.widthMultiplier = .035f;
            rope.sharedMaterial = mats["Prop"];
            rope.shadowCastingMode = ShadowCastingMode.Off;
            rope.enabled = false;
            tools.Rope = rope;
            pl.transform.position = World.Spawn;

            // ---- the deck ----
            var deck = new GameObject("Deck").transform;
            for (int x = -76; x <= 76; x += 8)
            {
                for (int z = -26; z <= -2; z += 8) Static(Put("Slab", deck, new Vector3(x, 0, z), (x * 7 + z * 3) % 4 * 90), solid: false);
                Static(Put("Edge", deck, new Vector3(x, .004f, 2.01f)), solid: false);
            }
            var deckCol = new GameObject("Deck collider");
            deckCol.transform.parent = deck;
            deckCol.layer = 11;
            Box(deckCol, new Vector3(0, -1, -14), new Vector3(160, 2, 32));
            Box(deckCol, new Vector3(0, .11f, 1.85f), new Vector3(160, .22f, .3f));
            // the ground beyond the deck (it stops at the pit's edge: under the heap it would show as a flat floor in every hole)
            var land = Quad("Land", new Vector2(-600, -600), new Vector2(600, 2), -.02f, new Color(.42f, .38f, .33f), 8);
            var landGo = Flat("Land", deck, land, mats["Ground"], false);
            // retaining walls around the pit, a fence on top
            var walls = new GameObject("Walls").transform;
            void Wall(Vector3 p, float yaw, float top = 12)
            {
                // the wall model runs from 34 m below the deck to 2 m above it; stretch it to end at the given height
                float sy = (top + 34) / 36f;
                var w = Put("Wall", walls, p, yaw);
                w.transform.localScale = new Vector3(1, sy, 1);
                w.transform.position = p + Vector3.up * (-34 + 34 * sy);
                Static(w, 0, false);
                Box(w, new Vector3(0, -16, -.5f), new Vector3(8.2f, 36, 1));
            }
            for (int x = -76; x <= 76; x += 8)
            {
                Wall(new Vector3(x, 0, 2), 0, 0);
                Wall(new Vector3(x, 0, 130), 180);
                Static(Put("Fence", walls, new Vector3(x, 12, 130.6f)), solid: false);
            }
            // ladders down the deck-side wall, so nobody is ever stuck at the bottom of their own hole
            for (int x = -72; x <= 72; x += 12)
            {
                var ld = Put("Ladder", walls, new Vector3(x + 2, 0, 2), 0);
                Static(ld, solid: false);
                ld.AddComponent<Ladder>();
            }
            for (int z = 6; z <= 126; z += 8)
            {
                Wall(new Vector3(-80, 0, z), 90);
                Wall(new Vector3(80, 0, z), -90);
                Static(Put("Fence", walls, new Vector3(-80.6f, 12, z), 90), solid: false);
                Static(Put("Fence", walls, new Vector3(80.6f, 12, z), 90), solid: false);
            }
            // flat ground above the side and back walls, so the rim reads as land
            Flat("Rim L", walls, Quad("RimL", new Vector2(-600, -40), new Vector2(-81, 700), 12, new Color(.4f, .37f, .33f), 4), mats["Ground"], true);
            Flat("Rim R", walls, Quad("RimR", new Vector2(81, -40), new Vector2(600, 700), 12, new Color(.4f, .37f, .33f), 4), mats["Ground"], true);
            Flat("Rim B", walls, Quad("RimB", new Vector2(-81, 131), new Vector2(81, 700), 12, new Color(.4f, .37f, .33f), 4), mats["Ground"], true);
            // the sea far behind
            var sea = Flat("Sea", walls, Quad("Sea", new Vector2(-900, 260), new Vector2(900, 1400), 2, new Color(.3f, .4f, .5f), 1), mats["Water"], false);

            // ---- things standing on the deck ----
            var burner = Put("Burner", deck, new Vector3(0, 0, -5.5f));
            Static(burner);
            var b = burner.AddComponent<Burner>();
            b.Hatch = Child(burner, "Hatch");
            var mouth = new GameObject("Mouth").transform;
            mouth.parent = burner.transform;
            mouth.localPosition = new Vector3(0, 2.05f, 1.5f);
            b.Mouth = mouth;
            b.Throat = Box(burner, new Vector3(0, 2.05f, 1.35f), new Vector3(1.5f, 1.35f, 1.5f), true);
            b.Glow = Lamp(burner.transform, new Vector3(0, 2.1f, 1.9f), new Color(1, .55f, .2f), 3, 9, true);
            Static(Put("Funnel", deck, new Vector3(0, 0, -5.5f)), solid: true);
            var term = Put("Terminal", deck, new Vector3(-6.5f, 0, -6), 0);
            Static(term);
            var t = term.AddComponent<Terminal>();
            t.Screen = Child(term, "Screen").GetComponent<Renderer>();
            t.Panel = doc.panelSettings;
            Box(term, new Vector3(0, 1.2f, 0), new Vector3(2.2f, 2.4f, 1.2f), true);
            Lamp(term.transform, new Vector3(-.3f, 1.4f, .6f), new Color(.5f, 1, .7f), .6f, 3);
            var kiosk = Put("Kiosk", deck, new Vector3(7.5f, 0, -6.5f), 0);
            Static(kiosk);
            var k = kiosk.AddComponent<Kiosk>();
            k.Sign = Child(kiosk, "Sign");
            Box(kiosk, new Vector3(0, 1.3f, .4f), new Vector3(3, 2.6f, 1.6f), true);
            Lamp(kiosk.transform, new Vector3(0, 2.5f, 1.2f), new Color(1, .8f, .5f), 1.2f, 6);
            var catHouse = Put("CatHouse", deck, new Vector3(-12, 0, -4), 20);
            Static(catHouse);
            var cat = Put("Cat", null, new Vector3(-11, 0, -2.5f), 160);
            var c = cat.AddComponent<Cat>();
            c.Body = Child(cat, "Body");
            c.Head = Child(cat, "Head");
            c.Tail = Child(cat, "Tail");
            // the model comes in flat (see lib.py); the head and tail ride on the body so they bob with it
            PrefabUtility.UnpackPrefabInstance(cat, PrefabUnpackMode.OutermostRoot, InteractionMode.AutomatedAction);
            c.Head.SetParent(c.Body, true);
            c.Tail.SetParent(c.Body, true);
            c.Home = catHouse.transform;
            Box(cat, new Vector3(0, .25f, 0), new Vector3(.5f, .5f, .7f), true);
            var bench = Put("Workbench", deck, new Vector3(14, 0, -10), -20);
            Static(bench);
            var val = Put("Val", bench.transform, Vector3.zero);
            val.transform.localPosition = new Vector3(0, 1.0f, 0);
            val.transform.localRotation = Quaternion.identity;
            var rb = bench.AddComponent<Robot>();
            rb.Parts = new[] { Child(val, "Tread"), Child(val, "Core"), Child(val, "Arms"), Child(val, "Head") };
            rb.Bot = val.transform;
            rb.Eye = Child(val, "Eye");
            PrefabUtility.UnpackPrefabInstance(val, PrefabUnpackMode.OutermostRoot, InteractionMode.AutomatedAction);
            rb.Eye.SetParent(Child(val, "Head"), true);
            Box(bench, new Vector3(0, 1, 0), new Vector3(2.4f, 2, 1.2f), true);
            var pad = Put("DronePad", deck, new Vector3(-16, 0, -10));
            Static(pad);
            var dr = game.AddComponent<Drones>();
            dr.Pad = pad.transform;
            dr.DronePrefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Resources/Prefabs/Drone.prefab");
            dr.MinerPrefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Resources/Prefabs/Miner.prefab");
            var lift = Put("Lift", deck, new Vector3(-24, 0, 2.1f), 0);
            Static(lift, 11, false);
            var lc = new GameObject("Lift use");
            lc.transform.parent = lift.transform;
            lc.transform.localPosition = Vector3.zero;
            lc.layer = 11;
            Box(lc, new Vector3(0, -15, 1.6f), new Vector3(3, 34, 2.4f), true);
            var li = lc.AddComponent<Lift>();
            li.Cage = Child(lift, "Cage");
            // the bow of the Genesis, sticking out of the back wall at the bottom
            var wreck = Put("Wreck", walls, new Vector3(34, -31, 128), 180);
            Static(wreck, 0);
            var wk = wreck.AddComponent<Wreck>();
            wk.Hatch = Child(wreck, "Hatch");
            Box(wreck, new Vector3(0, 2.6f, 1.5f), new Vector3(2, 1, 2), true);

            // dressing at the back of the deck
            // sodium lamps along both edges of the deck: warm pools of light for the wet concrete to catch
            for (int i = 0; i < 6; i++)
            {
                float x = -36 + i * 14;
                var lp = Put("LampPost", deck, new Vector3(x, 0, -.5f), 90);
                Static(lp);
                Lamp(lp.transform, new Vector3(.95f, 5.5f, 0), new Color(1, .7f, .36f), 2.4f, 15);
                var lb = Put("LampPost", deck, new Vector3(x + 7, 0, -28.6f), -90);
                Static(lb);
                Lamp(lb.transform, new Vector3(.95f, 5.5f, 0), new Color(1, .7f, .36f), 2.0f, 14);
            }
            Static(Put("Container", deck, new Vector3(-30, 0, -24), 90));
            Static(Put("Container", deck, new Vector3(-30, 2.6f, -24), 92));
            Static(Put("Container", deck, new Vector3(-22, 0, -27), 0));
            Static(Put("Container", deck, new Vector3(34, 0, -26), 4));
            Static(Put("Shed", deck, new Vector3(22, 0, -22), 180));
            Static(Put("Billboard", deck, new Vector3(0, 0, -29), 0));
            // lived-in clutter round the edges of the deck: drums and pallets by the containers, a tyre stack by the drone pad,
            // an appliance graveyard by the shed, cones where the lift comes up. Scenery only, so it's not on the pieces layer.
            // the junk models are built at whatever size reads best in the heap, so each prop is scaled to a real-world size
            // (its longest side, in metres) and dropped so it sits on the deck
            var size = new Dictionary<string, float> {
                ["WoodCrate"] = .62f, ["OilDrum"] = .9f, ["Tire"] = .66f, ["TrafficCone"] = .7f, ["Fridge"] = 1.75f, ["WashingMachine"] = .88f,
                ["Microwave"] = .52f, ["Radiator"] = .85f, ["PropaneTank"] = .95f, ["EngineBlock"] = .72f, ["CarDoor"] = 1.25f,
            };
            float Decor(string m, float x, float y, float z, float yaw, float rx = 0, float rz = 0)
            {
                var g = Put(m, deck, Vector3.zero, 0);
                var b = Model(m).GetComponentInChildren<MeshFilter>().sharedMesh.bounds;
                float k = size[m] / Mathf.Max(b.size.x, b.size.y, b.size.z);
                g.transform.localScale = Vector3.one * k;
                g.transform.rotation = Quaternion.Euler(rx, yaw, rz);
                // rest it on the deck (or on whatever y it's stacked at)
                var r = g.GetComponentsInChildren<Renderer>().Select(c => c.bounds).Aggregate((a, c) => { a.Encapsulate(c); return a; });
                g.transform.position = new Vector3(x, y - r.min.y, z);
                Static(g);
                return y + r.size.y;
            }
            float top = Decor("WoodCrate", -25.6f, 0, -21.2f, 12); Decor("WoodCrate", -25.5f, top, -21.3f, 31); Decor("WoodCrate", -24.8f, 0, -20.6f, -8);
            Decor("OilDrum", -27.2f, 0, -20.4f, 0); Decor("OilDrum", -27.7f, 0, -19.5f, 40); Decor("OilDrum", -26.4f, 0, -19.0f, 10, 90, 0);
            // a tyre's axle runs along x, so a quarter turn about z lays it flat for stacking
            top = Decor("Tire", -19.4f, 0, -14.2f, 0, 0, 90); top = Decor("Tire", -19.35f, top, -14.15f, 30, 0, 90); Decor("Tire", -19.45f, top, -14.25f, 70, 0, 90);
            Decor("Tire", -18.3f, 0, -15.2f, 20, 0, 8); Decor("TrafficCone", -20.6f, 0, -13.6f, 0); Decor("TrafficCone", -17.6f, 0, -13.3f, 0, 0, 84);
            Decor("Fridge", 26.4f, 0, -18.6f, -15); top = Decor("WashingMachine", 25.0f, 0, -17.3f, 20); Decor("Microwave", 25.0f, top, -17.3f, 35);
            Decor("Radiator", 27.6f, 0, -16.8f, -60, 0, -8); Decor("OilDrum", 19.4f, 0, -18.6f, 0); Decor("PropaneTank", 20.3f, 0, -18.9f, 0);
            Decor("TrafficCone", -21.6f, 0, -1.6f, 0); Decor("TrafficCone", -26.4f, 0, -1.6f, 0); Decor("TrafficCone", -22.8f, 0, -3.1f, 0, 0, 90);
            Decor("EngineBlock", 31.8f, 0, -21.6f, 25); Decor("CarDoor", 33.2f, 0, -21.0f, -70, 0, 72); Decor("Tire", 30.4f, 0, -20.4f, 10, 0, 90);
            for (int x = -76; x <= 76; x += 3) Static(Put("Railing", deck, new Vector3(x + 1.5f, 0, -29.8f)), solid: false);
            Static(Put("Gantry", walls, new Vector3(-60, 12, 70), 90), 0, false);
            // the harbour skyline: container cranes past the far rim, floodlight masts that light the heap at dusk
            foreach (var (x, z, yaw) in new[] { (-150f, 300f, 4f), (-72f, 345f, -3f), (118f, 318f, 2f), (196f, 372f, -6f) })
                Static(Put("Crane", walls, new Vector3(x, 12, z), yaw), 0, false);
            foreach (var (x, z) in new[] { (-88f, 30f), (88f, 30f), (-88f, 100f), (88f, 100f), (0f, 138f) })
            {
                var fm = Put("FloodMast", walls, new Vector3(x, 12, z), x < -1 ? -90 : x > 1 ? 90 : 0);
                Static(fm, 0, false);
                Lamp(fm.transform, new Vector3(0, 25, -3), new Color(1, .76f, .45f), 3.5f, 60);
            }
            for (int i = 0; i < 7; i++) Static(Put("Turbine", walls, new Vector3(-260 + i * 90, 12, 420 + (i % 2) * 60), 180), 0, false);

            EditorSceneManager.SaveScene(scene, ScenePath);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            AssetDatabase.SaveAssets();
        }

        static VolumeProfile Profile()
        {
            const string p = "Assets/Settings/Lost.asset";
            var v = AssetDatabase.LoadAssetAtPath<VolumeProfile>(p);
            if (v) AssetDatabase.DeleteAsset(p);
            v = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(v, p);
            var tm = v.Add<Tonemapping>(true);
            tm.mode.value = TonemappingMode.ACES;
            var bl = v.Add<Bloom>(true);
            bl.threshold.value = .95f;
            bl.intensity.value = .8f;
            bl.scatter.value = .65f;
            var ca = v.Add<ColorAdjustments>(true);
            ca.postExposure.value = .15f;
            ca.contrast.value = 10;
            ca.saturation.value = 8;
            var vg = v.Add<Vignette>(true);
            vg.intensity.value = .22f;
            vg.smoothness.value = .45f;
            var wb = v.Add<WhiteBalance>(true);
            wb.temperature.value = 6;
            foreach (var c in v.components) AssetDatabase.AddObjectToAsset(c, v);
            EditorUtility.SetDirty(v);
            AssetDatabase.SaveAssets();
            return v;
        }
    }

    /// <summary>
    /// Every model from Blender is drawn with one material: its submeshes are merged into one and each vertex remembers
    /// what it was made of (paint, metal, wood...) in uv2, which the shader turns into shine, grime and glow.
    /// </summary>
    public class LostModels : AssetPostprocessor
    {
        static readonly string[] Kinds = { "Paint", "Metal", "Wood", "Plastic", "Rubber", "Cloth", "Glass", "Emit", "Paper", "Rock", "Screen" };
        public override uint GetVersion() => 3;
        void OnPreprocessModel()
        {
            if (!assetPath.StartsWith("Assets/Models/")) return;
            var im = (ModelImporter)assetImporter;
            im.isReadable = true;
            im.animationType = ModelImporterAnimationType.None;
            im.importNormals = ModelImporterNormals.Import;
            im.importTangents = ModelImporterTangents.None;
            im.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            im.meshCompression = ModelImporterMeshCompression.Off;
        }
        void OnPostprocessModel(GameObject root)
        {
            if (!assetPath.StartsWith("Assets/Models/")) return;
            var prop = AssetDatabase.LoadAssetAtPath<Material>("Assets/Resources/Mats/Prop.mat");
            foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                var mf = r.GetComponent<MeshFilter>();
                var m = mf ? mf.sharedMesh : null;
                if (!m) continue;
                var srcMats = r.sharedMaterials;
                int n = m.subMeshCount;
                var uv2 = new Vector2[m.vertexCount];
                var all = new List<int>();
                for (int s = 0; s < n; s++)
                {
                    string mn = s < srcMats.Length && srcMats[s] ? srcMats[s].name : "Paint";
                    int dot = mn.IndexOf('.');
                    if (dot > 0) mn = mn.Substring(0, dot);
                    int kind = Mathf.Max(0, Array.IndexOf(Kinds, mn));
                    var tris = m.GetTriangles(s);
                    foreach (int i in tris) uv2[i] = new Vector2(kind, 0);
                    all.AddRange(tris);
                }
                m.SetUVs(1, uv2);
                m.subMeshCount = 1;
                m.SetTriangles(all, 0);
                m.RecalculateBounds();
                if (prop) r.sharedMaterials = new[] { prop };
            }
        }
    }
}
