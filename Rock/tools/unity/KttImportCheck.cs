using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

public static class KttImportCheck
{
    [Serializable]
    private class Case
    {
        public string name;
        public int vertices;
        public int triangles;
        public int submeshes;
        public bool normals;
        public bool uv0;
        public bool colors;
        public string[] materialNames;
        public string[] vertexChannels;
        public Vector3 min;
        public Vector3 max;
    }

    [Serializable]
    private class Report
    {
        public string status;
        public string unityVersion;
        public Case[] cases;
    }

    [Serializable]
    private class Expected
    {
        public string name;
        public Vector3 min;
        public Vector3 max;
        public bool requireUV;
        public bool requireColors;
        public bool requireMaterialSlots;
    }

    [Serializable]
    private class Expectations
    {
        public Expected[] cases;
    }

    public static void RunProduction()
    {
        var root = Directory.GetParent(Application.dataPath).FullName;
        var expectations = JsonUtility.FromJson<Expectations>(File.ReadAllText(Path.Combine(root, "unity-expected.json")));
        var cases = expectations.cases.Select(expected =>
        {
            var result = Read(expected.name, expected.requireUV, expected.min, expected.max);
            if (expected.requireMaterialSlots)
                CheckMaterialSlots(result);
            if (expected.requireColors && !result.colors)
                throw new InvalidOperationException($"Expected source vertex colors for {expected.name}");
            return result;
        }).ToArray();
        if (cases.Length == 0 || cases.Length % 3 != 0)
            throw new InvalidOperationException("Expected production FBX case groups of three");
        for (var index = 0; index < cases.Length; index += 3)
            if (cases[index + 1].triangles >= cases[index].triangles || cases[index + 2].triangles != 12)
                throw new InvalidOperationException("Expected LOD0, lower LOD1, and a 12-triangle collision box");
        WriteReport("unity-production-result.json", cases);
    }

    private static void CheckMaterialSlots(Case fixture)
    {
        if (fixture.submeshes < 2 || !fixture.materialNames.Any(name => name.Contains("KTT_Exterior")) ||
            !fixture.materialNames.Any(name => name.Contains("KTT_Interior")))
            throw new InvalidOperationException($"Missing classified material slots: {JsonUtility.ToJson(fixture)}");
    }

    private static void WriteReport(string filename, params Case[] cases)
    {
        var report = new Report { status = "passed", unityVersion = Application.unityVersion, cases = cases };
        var output = Path.Combine(Directory.GetParent(Application.dataPath).FullName, filename);
        File.WriteAllText(output, JsonUtility.ToJson(report, prettyPrint: true));
        Debug.Log($"KTT_IMPORT_PASS {output}");
    }

    private static Case Read(string name, bool requireUV, Vector3 minimum, Vector3 maximum)
    {
        var path = $"Assets/Geometry/{name}.fbx";
        var importer = AssetImporter.GetAtPath(path) as ModelImporter;
        if (importer == null)
            throw new InvalidOperationException($"No FBX ModelImporter for {path}");

        importer.isReadable = true;
        importer.importNormals = ModelImporterNormals.Import;
        importer.bakeAxisConversion = true;
        importer.SaveAndReimport();
        var root = AssetDatabase.LoadAssetAtPath<GameObject>(path);
        if (root == null)
            throw new InvalidOperationException($"No GameObject root for {path}");

        var instance = UnityEngine.Object.Instantiate(root);
        try
        {
            var meshes = instance.GetComponentsInChildren<MeshFilter>().Select(filter => filter.sharedMesh).ToArray();
            var renderers = instance.GetComponentsInChildren<MeshRenderer>();
            if (meshes.Length == 0 || renderers.Length == 0)
                throw new InvalidOperationException($"Empty model: {path}");
            var bounds = renderers[0].bounds;
            foreach (var renderer in renderers.Skip(1))
                bounds.Encapsulate(renderer.bounds);
            var summary = new Case { name = name, vertices = meshes.Sum(mesh => mesh.vertexCount),
                                     triangles = meshes.Sum(mesh => mesh.triangles.Length / 3),
                                     submeshes = meshes.Sum(mesh => mesh.subMeshCount),
                                     normals = meshes.All(mesh => mesh.normals.Length == mesh.vertexCount),
                                     uv0 = meshes.All(mesh => mesh.uv.Length == mesh.vertexCount),
                                     colors = meshes.Any(mesh => mesh.colors.Length == mesh.vertexCount),
                                     materialNames = renderers.SelectMany(renderer => renderer.sharedMaterials)
                                         .Where(material => material != null).Select(material => material.name).Distinct().ToArray(),
                                     vertexChannels = meshes.SelectMany(mesh => mesh.GetVertexAttributes())
                                         .Select(attribute => attribute.attribute.ToString()).Distinct().ToArray(),
                                     min = bounds.min, max = bounds.max };
            if (!summary.normals || (requireUV && !summary.uv0) ||
                Vector3.Distance(summary.min, minimum) > 0.0002f ||
                Vector3.Distance(summary.max, maximum) > 0.0002f)
                throw new InvalidOperationException($"Unexpected importer output: {JsonUtility.ToJson(summary)}");
            return summary;
        }
        finally
        {
            UnityEngine.Object.DestroyImmediate(instance);
        }
    }
}
