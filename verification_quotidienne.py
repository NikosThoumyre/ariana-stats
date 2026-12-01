import pandas as pd

print("🔍 SCANNER QUOTIDIEN : Analyse du dernier jour enregistré...\n")

def safe_float(val):
    if pd.isna(val) or str(val).strip() in ['-', '']: return 0.0
    return float(str(val).replace(',', '').replace(' ', '').replace('+', ''))

try:
    # 1. Chargement de l'historique
    df = pd.read_csv("historique_ariana.csv", encoding="utf-8-sig")
    
    # 2. On trouve automatiquement les deux dernières dates
    dates = sorted(df['Date'].unique(), reverse=True)
    
    if len(dates) < 2:
        print("❌ Pas assez de jours dans l'historique pour comparer.")
        exit()
        
    date_ajd = dates[0]
    date_hier = dates[1]
    
    print(f"📅 Comparaison : {date_hier} ➔ {date_ajd}\n")
    
    df_ajd = df[df['Date'] == date_ajd]
    df_hier = df[df['Date'] == date_hier]
    
    chansons_ajd = set(df_ajd['Song Title'].unique())
    chansons_hier = set(df_hier['Song Title'].unique())
    
    print(f"📊 VOLUME GLOBAL DES PISTES :")
    print(f"   - La veille : {len(chansons_hier)} chansons classées.")
    print(f"   - Le jour J : {len(chansons_ajd)} chansons classées.\n")
    
    # 3. Calcul des différences
    disparues = chansons_hier - chansons_ajd
    apparues = chansons_ajd - chansons_hier
    
    # --- AFFICHAGE DES DISPARITIONS ---
    print(f"❌ CHANSONS QUI ONT DISPARU LE {date_ajd} :")
    if not disparues:
        print("   (Aucune chanson n'a disparu, tout va bien !)")
    else:
        for c in sorted(disparues):
            try:
                streams = safe_float(df_hier[df_hier['Song Title'] == c]['Streams'].iloc[0])
                print(f"   - {c} (faisait {streams:,.0f} streams la veille)")
            except:
                print(f"   - {c}")
                
    # --- AFFICHAGE DES APPARITIONS ---
    print(f"\n✨ NOUVELLES CHANSONS APPARUES LE {date_ajd} :")
    if not apparues:
        print("   (Aucune nouvelle chanson)")
    else:
        for c in sorted(apparues):
            try:
                streams = safe_float(df_ajd[df_ajd['Song Title'] == c]['Streams'].iloc[0])
                print(f"   - {c} (a fait son entrée avec {streams:,.0f} streams)")
            except:
                print(f"   - {c}")

    print("\n💡 ACTION RECOMMANDÉE :")
    if disparues:
        print("Si une chanson disparue n'a pas réapparu sous un autre nom (renommage), ajoute-la dans ton 'chansons_fantomes.csv' !")
    else:
        print("Ta base de données est saine, tu peux dormir sur tes deux oreilles !")

except Exception as e:
    print(f"Erreur lors de l'analyse : {e}")