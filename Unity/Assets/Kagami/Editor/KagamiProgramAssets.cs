using System.Collections.Generic;
using UdonSharp;
using UnityEditor;
using UnityEngine;
public static class KagamiProgramAssets
{
    [MenuItem("Tools/Kagami/Prepare Udon Programs")]
    public static void Prepare()
    {
        var existing = new HashSet<MonoScript>();
        foreach (var guid in AssetDatabase.FindAssets("t:UdonSharpProgramAsset"))
        {
            var asset = AssetDatabase.LoadAssetAtPath<UdonSharpProgramAsset>(AssetDatabase.GUIDToAssetPath(guid));
            if (asset != null && asset.sourceCsScript != null) existing.Add(asset.sourceCsScript);
        }
        const string folder = "Assets/Kagami/Programs";
        if (!AssetDatabase.IsValidFolder(folder)) AssetDatabase.CreateFolder("Assets/Kagami", "Programs");
        int created = 0;
        foreach (var guid in AssetDatabase.FindAssets("t:MonoScript", new[] { "Assets/Kagami" }))
        {
            var script = AssetDatabase.LoadAssetAtPath<MonoScript>(AssetDatabase.GUIDToAssetPath(guid));
            var type = script != null ? script.GetClass() : null;
            if (type == null || type.IsAbstract || !typeof(UdonSharpBehaviour).IsAssignableFrom(type) || existing.Contains(script)) continue;
            var asset = ScriptableObject.CreateInstance<UdonSharpProgramAsset>();
            asset.sourceCsScript = script;
            var path = AssetDatabase.GenerateUniqueAssetPath(folder + "/" + type.Name + "Program.asset");
            AssetDatabase.CreateAsset(asset, path);
            existing.Add(script);
            created++;

        }
        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh();
        Debug.Log("Kagami: created " + created + " Udon program assets. Compile all UdonSharp programs before generating the scene.");
    }
}