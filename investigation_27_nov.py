import pandas as pd

print("🔍 ENQUÊTE : Que s'est-il passé lors de la dernière mise à jour ?\n")

# 1. Vérification du compteur de Tracks global
try:
    df_res = pd.read_csv("historique_resume.csv", encoding="utf-8-sig")
    df_trk = df_res[df_res['Catégorie'] == 'Tracks'].sort_values('Date', ascending=False)
    
    date_ajd = df_trk.iloc[0]['Date']
    date_hier = df_trk.iloc[1]['Date']
    
    trk_ajd = df_trk.iloc[0]['Total']
    trk_hier = df_trk.iloc[1]['Total']
    
    print(f"🌍 ÉVOLUTION DU COMPTEUR DE TRACKS :")
    print(f"   - Le {date_hier} : {trk_hier} chansons")
    print(f"   - Le {date_ajd} : {trk_ajd} chansons")
    print(f"   => Différence : {int(trk_ajd) - int(trk_hier)} chanson(s)\n")
except Exception as e:
    print("Impossible de lire le résumé :", e)

# 2. Vérification des chansons individuelles
try:
    df = pd.read_csv("historique_ariana.csv", encoding="utf-8-sig")
    
    # On récupère les deux dernières dates du fichier
    dates = sorted(df['Date'].unique(), reverse=True)
    d_ajd = dates[0]
    d_hier = dates[1]
    
    df_ajd = df[df['Date'] == d_ajd]
    df_hier = df[df['Date'] == d_hier]
    
    chansons_ajd = set(df_ajd['Song Title'].unique())
    chansons_hier = set(df_hier['Song Title'].unique())
    
    disparues = chansons_hier - chansons_ajd
    apparues = chansons_ajd - chansons_hier
    
    print(f"❌ CHANSONS QUI ONT DISPARU LE {d_ajd} :")
    if not disparues:
        print("   (Aucune chanson n'a disparu)")
    else:
        for c in disparues:
            streams = df_hier[df_hier['Song Title'] == c]['Streams'].iloc[0]
            print(f"   - {c} (avait {streams:,} streams la veille)")
            
    print(f"\n✨ NOUVELLES CHANSONS APPARUES LE {d_ajd} :")
    if not apparues:
        print("   (Aucune nouvelle chanson)")
    else:
        for c in apparues:
            streams = df_ajd[df_ajd['Song Title'] == c]['Streams'].iloc[0]
            print(f"   - {c} (a fait son entrée avec {streams:,} streams)")

except Exception as e:
    print("Erreur lors de l'analyse des chansons :", e)