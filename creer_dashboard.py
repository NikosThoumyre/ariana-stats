import pandas as pd
from datetime import datetime
import json
import html
import math
import os

# --- FONCTIONS UTILITAIRES ---
def rendre_cliquable(row, colonne_titre, uid_col='Unique_ID'):
    titre = row[colonne_titre]
    uid_safe = row[uid_col].replace("'", "\\'").replace('"', '&quot;')
    titre_affiche = html.escape(str(titre))
    return f'<a href="javascript:void(0)" onclick="afficherDetailsChanson(\'{uid_safe}\')" class="song-link" title="Voir les graphiques de {titre_affiche}">{titre_affiche}</a>'

def format_en(x):
    if pd.isna(x) or str(x).strip() == '-': return '-'
    try:
        clean_x = str(x).replace(',', '').replace(' ', '').replace('+', '')
        return f"{int(float(clean_x)):,}"
    except:
        return str(x)

def format_evo(diff):
    if pd.isna(diff) or str(diff).strip() == '-': return '-'
    try:
        clean_val = str(diff).replace(',', '').replace(' ', '').replace('+', '')
        val = int(float(clean_val))
        if val > 0:
            return f"<span style='color: #28a745; font-weight: bold;'>+{val:,}</span>"
        elif val < 0:
            return f"<span style='color: #dc3545; font-weight: bold;'>{val:,}</span>"
        else:
            return "0"
    except:
        return str(diff)

def clean_compare(val1, val2):
    if pd.isna(val1) or pd.isna(val2): return False
    try:
        v1 = int(float(str(val1).replace(',', '').replace(' ', '').replace('+', '')))
        v2 = int(float(str(val2).replace(',', '').replace(' ', '').replace('+', '')))
        return v1 == v2
    except:
        return str(val1).strip() == str(val2).strip()

def resolve_track_id(t):
    return t if "___" in t else f"{t}___0"

# ==========================================
# 0. LE DICTIONNAIRE DES ALBUMS
# ==========================================
ALBUM_TRACKS = {
    "Yours Truly": ["Honeymoon Avenue", "Baby I___0", "Right There", "Tattooed Heart", "Lovin' It", "Piano", "Daydreamin'", "The Way", "You'll Never Know", "Almost Is Never Enough", "* Popular Song", "Better Left Unsaid"],
    "Yours Truly (Tenth Anniversary Edition)": ["Honeymoon Avenue", "Baby I___0", "Right There", "Tattooed Heart", "Lovin' It", "Piano", "Daydreamin'", "The Way", "You'll Never Know", "Almost Is Never Enough", "* Popular Song", "Better Left Unsaid", "Honeymoon Avenue - Live from London", "Daydreamin' - Live from London", "Baby I - Live from London", "Tattooed Heart - Live from London", "Right There - Live from London (feat. Big Sean)", "The Way - Live from London (feat. Mac Miller)"],
    "Christmas Kisses": ["Last Christmas", "Love Is Everything", "Snow In California", "Santa Baby", "Santa Tell Me"],
    "My Everything": ["Intro___0", "Problem", "One Last Time___0", "Why Try", "Break Free", "Best Mistake", "Be My Baby", "Break Your Heart Right Back", "Love Me Harder", "Just A Little Bit Of Your Heart", "Hands On Me", "My Everything"],
    "My Everything (Deluxe)": ["Intro___0", "Problem", "One Last Time___0", "Why Try", "Break Free", "Best Mistake", "Be My Baby", "Break Your Heart Right Back", "Love Me Harder", "Just A Little Bit Of Your Heart", "Hands On Me", "My Everything", "* Bang Bang", "Only 1", "You Don't Know Me"],
    "My Everything (Tenth Anniversary Edition)": ["Intro___0", "Problem", "One Last Time___0", "Why Try", "Break Free", "Best Mistake", "Be My Baby", "Break Your Heart Right Back", "Love Me Harder", "Just A Little Bit Of Your Heart", "Hands On Me", "My Everything", "* Bang Bang", "Only 1", "You Don't Know Me", "Cadillac Song", "Too Close"],
    "Christmas & Chill": ["Intro___1", "Wit It This Christmas", "December", "Not Just On Christmas", "True Love", "Winter Things"],
    "Dangerous Woman": ["Moonlight", "Dangerous Woman", "Be Alright", "Into You", "Side To Side", "Let Me Love You", "Greedy", "Leave Me Lonely", "Everyday", "Bad Decisions", "Thinking Bout You"],
    "Dangerous Woman (Deluxe)": ["Moonlight", "Dangerous Woman", "Be Alright", "Into You", "Side To Side", "Let Me Love You", "Greedy", "Leave Me Lonely", "Everyday", "Sometimes", "I Don't Care", "Bad Decisions", "Touch It", "Knew Better / Forever Boy", "Thinking Bout You", "Step On Up", "Jason's Song (Gave It Away)"],
    "Dangerous Woman (Tenth Anniversary Edition)": ["Moonlight", "Dangerous Woman", "Be Alright", "Into You", "Side To Side", "Let Me Love You", "Greedy", "Leave Me Lonely", "Everyday", "Sometimes", "I Don't Care", "Bad Decisions", "Touch It", "Knew Better / Forever Boy", "Thinking Bout You", "Step On Up", "Jason's Song (Gave It Away)", "Focus", "Knew Better Part Two"],
    "Sweetener": ["raindrops (an angel cried)", "blazed (feat. Pharrell Williams)", "the light is coming (feat. Nicki Minaj)", "R.E.M", "God is a woman", "sweetener", "successful", "everytime", "breathin", "no tears left to cry", "borderline (feat. Missy Elliott)", "better off", "goodnight n go", "pete davidson", "get well soon"],
    "thank u, next": ["imagine", "needy", "NASA", "bloodline", "fake smile", "bad idea", "make up", "ghostin", "in my head", "7 rings", "thank u, next", "break up with your girlfriend, i'm bored"],
    "k bye for now (swt live)": ["raindrops (an angel cried) - live", "god is a woman - live", "bad idea - live", "break up with your girlfriend, i'm bored - live", "r.e.m - live", "be alright - live", "sweetener - live", "successful - live", "side to side - live", "7 rings - live", "love me harder - live", "breathin - live", "needy - live", "fake smile - live", "make up - live", "right there - live", "you'll never know - live", "break your heart right back - live", "nasa - live", "tattooed heart - live", "only 1 - live", "goodnight n go - live", "get well soon - live", "in my head interlude - live", "everyday - live", "the light is coming - live", "into you - live", "my heart belongs to daddy - live", "dangerous woman - live", "break free - live", "no tears left to cry - live", "thank u, next - live"],
    "Positions": ["shut up", "34+35", "motive (with Doja Cat)", "just like magic", "off the table (with The Weeknd)", "six thirty", "safety net (feat. Ty Dolla $ign)", "my hair", "nasty", "west side", "love language", "positions", "obvious", "pov"],
    "Positions (Deluxe)": ["shut up", "34+35", "motive (with Doja Cat)", "just like magic", "off the table (with The Weeknd)", "six thirty", "safety net (feat. Ty Dolla $ign)", "my hair", "nasty", "west side", "love language", "positions", "obvious", "pov", "someone like u - interlude", "test drive", "34+35 Remix (feat. Doja Cat, Megan Thee Stallion) - Remix", "worst behavior", "main thing"],
    "eternal sunshine": ["intro (end of the world)", "bye", "don't wanna break up again", "Saturn Returns Interlude", "eternal sunshine", "supernatural", "true story", "the boy is mine", "yes, and?", "we can't be friends (wait for your love)", "i wish i hated you", "imperfect for you", "ordinary things (feat. Nonna)"],
    "eternal sunshine deluxe: brighter days ahead": ["intro (end of the world)", "bye", "don't wanna break up again", "Saturn Returns Interlude", "eternal sunshine", "supernatural", "true story", "the boy is mine", "yes, and?", "we can't be friends (wait for your love)", "i wish i hated you", "imperfect for you", "ordinary things (feat. Nonna)", "intro (end of the world) - extended", "twilight zone", "warm", "dandelion", "past life", "Hampstead"],
    "petal": ["kiss me", "hate that i made you love me", "petal", "stay", "oh well", "big feelings", "freak", "warning signs (interlude)", "like i do", "never get over me", "bad thing (bunny hop)", "nowhere, nobody"],
    "the eternal sunshine tour live": ["yes, and? - live from the eternal sunshine tour", "positions - live from the eternal sunshine tour", "dandelion - live from the eternal sunshine tour", "the boy is mine - live from the eternal sunshine tour", "eternal sunshine - live from the eternal sunshine tour", "just like magic - live from the eternal sunshine tour", "thank u, next - live from the eternal sunshine tour", "7 rings - live from the eternal sunshine tour", "imperfect for you - live from the eternal sunshine tour", "warm - live from the eternal sunshine tour", "safety net - live from the eternal sunshine tour", "one last time - live from the eternal sunshine tour", "rain on me - live from the eternal sunshine tour", "break free - live from the eternal sunshine tour", "twilight zone - live from the eternal sunshine tour", "past life - live from the eternal sunshine tour", "dangerous woman - live from the eternal sunshine tour", "honeymoon avenue - live from the eternal sunshine tour", "hampstead - live from the eternal sunshine tour", "into you - live from the eternal sunshine tour", "hate that i made you love me - live from the eternal sunshine tour", "we can't be friends (wait for your love) - live from the eternal sunshine tour", "supernatural - live from the eternal sunshine tour"]
}

# ==========================================
# 1. DONNÉES CHANSONS & CALCULS
# ==========================================
df = pd.read_csv("historique_ariana.csv")
df['Date_obj'] = pd.to_datetime(df['Date'])
df['Occurence'] = df.groupby(['Date', 'Song Title']).cumcount()
df['Unique_ID'] = df['Song Title'] + "___" + df['Occurence'].astype(str)
df['Streams_num'] = pd.to_numeric(df['Streams'], errors='coerce').fillna(0)
df['Daily_num'] = pd.to_numeric(df['Daily'], errors='coerce').fillna(0)

dates = sorted(df['Date'].unique(), reverse=True)
date_jour = dates[0]
df_jour = df[df['Date'] == date_jour].copy()

if len(dates) >= 2:
    df_evolution = pd.merge(df_jour, df[df['Date'] == dates[1]], on=['Song Title', 'Occurence'], suffixes=('_Aujourdhui', '_Hier'))
    df_evolution['Différence'] = df_evolution['Daily_num_Aujourdhui'] - df_evolution['Daily_num_Hier']
    df_affichage_evo = df_evolution[['Song Title', 'Daily_num_Aujourdhui', 'Daily_num_Hier', 'Différence', 'Unique_ID_Aujourdhui']].copy()
    df_affichage_evo = df_affichage_evo.rename(columns={'Unique_ID_Aujourdhui': 'Unique_ID'})
else:
    df_affichage_evo = pd.DataFrame(columns=['Song Title', 'Daily_num_Aujourdhui', 'Daily_num_Hier', 'Différence', 'Unique_ID'])

df_global = df_jour.copy()
df_global['Chanson'] = df_global.apply(lambda r: rendre_cliquable(r, 'Song Title'), axis=1)
df_global['Streams '] = df_global['Streams_num'].apply(format_en)
df_global['Daily '] = df_global['Daily_num'].apply(format_en)
html_tableau_global = df_global[['Chanson', 'Streams ', 'Daily ']].fillna('-').to_html(index=False, classes="table-chansons sortable auto-index", escape=False)

if len(dates) >= 2:
    df_evo_visuel = df_affichage_evo.copy()
    df_evo_visuel['Chanson'] = df_evo_visuel.apply(lambda r: rendre_cliquable(r, 'Song Title'), axis=1)
    df_evo_visuel['Daily Actuel '] = df_evo_visuel['Daily_num_Aujourdhui'].apply(format_en)
    df_evo_visuel['Daily Veille '] = df_evo_visuel['Daily_num_Hier'].apply(format_en)
    df_evo_visuel['Évolution (Différence)'] = df_evo_visuel['Différence'].apply(format_evo)
    df_evo_visuel = df_evo_visuel[['Chanson', 'Daily Actuel ', 'Daily Veille ', 'Évolution (Différence)']]
    html_tableau_evo = df_evo_visuel.to_html(index=False, classes="table-chansons sortable auto-index", escape=False)
else:
    html_tableau_evo = "<p style='text-align:center;'><em>⏳ Reviens à la prochaine mise à jour pour voir les évolutions !</em></p>"

date_obj_jour = datetime.strptime(date_jour, "%Y-%m-%d")
jours_restants = (datetime(date_obj_jour.year, 12, 31) - date_obj_jour).days
df_pred = df_jour.copy()
df_pred['Prédiction'] = df_pred['Streams_num'] + (df_pred['Daily_num'] * jours_restants)
df_pred = df_pred.sort_values(by='Prédiction', ascending=False)
df_pred['Chanson'] = df_pred.apply(lambda r: rendre_cliquable(r, 'Song Title'), axis=1)
df_pred['Streams Actuels '] = df_pred['Streams_num'].apply(format_en)
df_pred['Daily Actuel '] = df_pred['Daily_num'].apply(format_en)
df_pred[f'Prédiction (au 31 Déc {date_obj_jour.year})'] = df_pred['Prédiction'].apply(format_en)
df_pred_final = df_pred[['Chanson', 'Streams Actuels ', 'Daily Actuel ', f'Prédiction (au 31 Déc {date_obj_jour.year})']]
html_tableau_pred = df_pred_final.to_html(index=False, classes="table-chansons sortable auto-index", escape=False)

df_ms = df_jour[df_jour['Daily_num'] > 0].copy()
df_ms['Next Milestone'] = df_ms['Streams_num'].apply(lambda s: math.ceil((s + 1) / 100_000_000) * 100_000_000)
df_ms['Remaining'] = df_ms['Next Milestone'] - df_ms['Streams_num']
df_ms['Days Away'] = (df_ms['Remaining'] / df_ms['Daily_num']).apply(math.ceil)
df_ms = df_ms.sort_values('Days Away').head(20)
df_ms['Chanson'] = df_ms.apply(lambda r: rendre_cliquable(r, 'Song Title'), axis=1)
df_ms['Target '] = df_ms['Next Milestone'].apply(format_en)
df_ms['Remaining Streams '] = df_ms['Remaining'].apply(format_en)
df_ms['Estimated Days '] = df_ms['Days Away'].apply(format_en)
html_tableau_ms = df_ms[['Chanson', 'Target ', 'Remaining Streams ', 'Estimated Days ']].to_html(index=False, classes="table-chansons sortable auto-index", escape=False)

overtakes =[]
records_actifs = df_jour[df_jour['Daily_num'] > 0].sort_values('Streams_num', ascending=False).to_dict('records')
for i in range(len(records_actifs)):
    chanson_cible = records_actifs[i]
    for j in range(i+1, len(records_actifs)):
        chanson_poursuivant = records_actifs[j]
        if chanson_poursuivant['Daily_num'] > chanson_cible['Daily_num']:
            vitesse_rattrapage = chanson_poursuivant['Daily_num'] - chanson_cible['Daily_num']
            ecart_streams = chanson_cible['Streams_num'] - chanson_poursuivant['Streams_num']
            overtakes.append({
                'Overtaker_UID': chanson_poursuivant['Unique_ID'], 'Overtaker': chanson_poursuivant['Song Title'],
                'Target_UID': chanson_cible['Unique_ID'], 'Target': chanson_cible['Song Title'],
                'Diff': ecart_streams, 'Speed': vitesse_rattrapage, 'Days': math.ceil(ecart_streams / vitesse_rattrapage)
            })

df_over = pd.DataFrame(overtakes)
if not df_over.empty:
    df_over = df_over.sort_values('Days').head(25)
    df_over['Chanson Rapide 🚀'] = df_over.apply(lambda r: rendre_cliquable(r, 'Overtaker', 'Overtaker_UID'), axis=1)
    df_over['Chanson Rattrapée 🎯'] = df_over.apply(lambda r: rendre_cliquable(r, 'Target', 'Target_UID'), axis=1)
    df_over['Écart Actuel '] = df_over['Diff'].apply(format_en)
    df_over['Vitesse de rattrapage '] = df_over['Speed'].apply(lambda x: f"+{format_en(x)}/jour")
    df_over['Jours Estimés '] = df_over['Days'].apply(format_en)
    html_tableau_overtake = df_over[['Chanson Rapide 🚀', 'Chanson Rattrapée 🎯', 'Écart Actuel ', 'Vitesse de rattrapage ', 'Jours Estimés ']].to_html(index=False, classes="table-chansons sortable auto-index", escape=False)
else:
    html_tableau_overtake = "<p style='text-align:center; padding:20px;'>Aucun dépassement en cours détecté.</p>"

# --- 💡 NOUVEAU : LE CLUB DES MILLIARDAIRES (VINYL PLAQUES) ---

# 1. TON DICTIONNAIRE MANUEL DES IMAGES (Tu peux ajouter toutes tes chansons ici !)
SONG_COVERS = {
    "7 rings": "https://i.scdn.co/image/ab67616d0000b27356ac7b86e090f307e218e9c8",
    "thank u, next": "https://i.scdn.co/image/ab67616d0000b27356ac7b86e090f307e218e9c8",
    "Into You": "https://m.media-amazon.com/images/I/71rtbFVgVuL.jpg",
    "* Save Your Tears (Remix) (with Ariana Grande) - Bonus Track": "https://www.udiscovermusic.com/wp-content/uploads/2021/04/The-Weeknd-Save-Your-Tears-Remix-1.jpg",
    "One Last Time": "https://imusic.b-cdn.net/images/item/original/527/0602537939527.jpg?ariana-grande-2014-my-everything-cd&class=scaled&v=1406816989",
    "we can't be friends (wait for your love)": "https://i.scdn.co/image/ab67616d0000b2738b58d20f1b77295730db15b4",
    "Side To Side": "https://m.media-amazon.com/images/I/71rtbFVgVuL.jpg",
    "positions": "https://tse4.mm.bing.net/th/id/OIP.yeFgIigxjNUVjX5w895OHgHaHa?r=0&rs=1&pid=ImgDetMain&o=7&rm=3",
    "* Bang Bang": "https://imusic.b-cdn.net/images/item/original/527/0602537939527.jpg?ariana-grande-2014-my-everything-cd&class=scaled&v=1406816989",
    "Dangerous Woman": "https://m.media-amazon.com/images/I/71rtbFVgVuL.jpg",
    "no tears left to cry": "https://m.media-amazon.com/images/I/81FH-xfuK5L.jpg",
    "Santa Tell Me": "https://is1-ssl.mzstatic.com/image/thumb/Music124/v4/9d/3d/87/9d3d8798-121e-e55b-5fbd-f4eed06302a4/14UMGIM55455.rgb.jpg/1200x1200bf-60.jpg",
    "Love Me Harder": "https://imusic.b-cdn.net/images/item/original/527/0602537939527.jpg?ariana-grande-2014-my-everything-cd&class=scaled&v=1406816989",
    "Stuck with U (with Justin Bieber)": "https://tse1.mm.bing.net/th/id/OIP.ZEh2Yicz6PaPTU1q7EvmDAHaGp?r=0&rs=1&pid=ImgDetMain&o=7&rm=3",
    "* Die For You (with Ariana Grande) - Remix": "https://images.lifestyleasia.com/wp-content/uploads/sites/5/2023/02/23164500/Die-for-you-remix.jpg",
    "God is a woman": "https://m.media-amazon.com/images/I/81FH-xfuK5L.jpg",
    "Break Free": "https://imusic.b-cdn.net/images/item/original/527/0602537939527.jpg?ariana-grande-2014-my-everything-cd&class=scaled&v=1406816989",
    "* Rain On Me (with Ariana Grande)": "https://cdn.sanity.io/images/iujqne6u/3xlc4ub9mmgaxaz7/f63a6ab38615cc104a39216ade364dff9488e2c9-4200x4200.jpg?w=1920&q=70&auto=format",
    "34+35": "https://tse4.mm.bing.net/th/id/OIP.yeFgIigxjNUVjX5w895OHgHaHa?r=0&rs=1&pid=ImgDetMain&o=7&rm=3",
    "Problem": "https://imusic.b-cdn.net/images/item/original/527/0602537939527.jpg?ariana-grande-2014-my-everything-cd&class=scaled&v=1406816989",
    "break up with your girlfriend, i'm bored": "https://i.scdn.co/image/ab67616d0000b27356ac7b86e090f307e218e9c8",
    "boyfriend (with Social House)": "https://th.bing.com/th/id/R.1578ea76874af1f0d38bdb9de886a747?rik=Zkuja9e46J1v3w&pid=ImgRaw&r=0"
    # Ajoute les autres chansons ici au format "Titre exact du CSV": "Lien de l'image",
}

# 2. On filtre les chansons à +1 Milliard et on les trie
df_billion = df_jour[df_jour['Streams_num'] >= 1_000_000_000].sort_values('Streams_num', ascending=False)
df_billion['Billions'] = (df_billion['Streams_num'] // 1_000_000_000).astype(int)

# 💡 NOUVEAU : On compte le total absolu des chansons milliardaires
total_billionaires = len(df_billion)

html_billion_club = ""

# 3. On crée une section pour CHAQUE palier
for b in sorted(df_billion['Billions'].unique(), reverse=True):
    df_tier = df_billion[df_billion['Billions'] == b]
    
    # 💡 NOUVEAU : On compte le nombre de chansons dans CE palier précis
    count_tier = len(df_tier)
    
    if b >= 3:
        color = "#0F52BA" 
        club_name = f"💎 {b} BILLION CLUB ({count_tier})"
    elif b == 2:
        color = "#d4af37" 
        club_name = f"👑 2 BILLION CLUB ({count_tier})"
    else:
        color = "#e5e4e2" 
        club_name = f"💿 1 BILLION CLUB ({count_tier})"
        
    html_billion_club += f"<h3 style='color: {color}; text-align: center; margin: 40px 0 20px 0; border-bottom: 1px solid {color}; padding-bottom: 10px; font-size: 1.3em;'>{club_name}</h3>"
    html_billion_club += "<div class='plaque-grid'>"
    
    for idx, row in df_tier.iterrows():
        uid = row['Unique_ID']
        titre_brut = row['Song Title']
        streams = row['Streams_num']
        
        cover = SONG_COVERS.get(titre_brut, "https://i.scdn.co/image/ab6761610000e5ebcdce7620dc940db079bf4952")
        titre_escape = html.escape(titre_brut)
        uid_safe = uid.replace("'", "\\'").replace('"', '&quot;')
        
        html_billion_club += f"""
        <div class="plaque-card" style="border-color: {color};" onclick="afficherDetailsChanson('{uid_safe}')" title="Voir les graphiques de {titre_escape}">
            <div class="plaque-title" style="color: {color};">{b} Billion Club</div>
            <div class="vinyl" style="background-image: url('{cover}'); border-color: {color};">
                <div class="vinyl-hole"></div>
            </div>
            <div class="plaque-song">{titre_escape}</div>
            <div class="plaque-streams">{format_en(streams)}</div>
        </div>
        """
    html_billion_club += "</div>"

# ==========================================
# 2. LOGIQUE DES ALBUMS
# ==========================================
album_list_stats = []
album_pred_list_stats = [] # 💡 NOUVEAU
albums_js_data = {}
html_album_tracklists = ""
html_album_pred_tracklists = "" # 💡 NOUVEAU

for i, (nom_album, tracklist_brute) in enumerate(ALBUM_TRACKS.items()):
    uids_album = [resolve_track_id(t) for t in tracklist_brute]
    alb_jour = df_jour[df_jour['Unique_ID'].isin(uids_album)]
    tot_jour = alb_jour['Streams_num'].sum()
    daily_jour = alb_jour['Daily_num'].sum()
    
    daily_veille = 0
    if len(dates) >= 2:
        alb_veille = df[df['Date'] == dates[1]]
        alb_veille = alb_veille[alb_veille['Unique_ID'].isin(uids_album)]
        daily_veille = alb_veille['Daily_num'].sum()
        
    lien_cliquable = f'<a href="javascript:void(0)" onclick="afficherDetailsAlbum({i}, \'perf\')" class="song-link">💿 {html.escape(nom_album)}</a>'
    lien_cliquable_pred = f'<a href="javascript:void(0)" onclick="afficherDetailsAlbum({i}, \'pred\')" class="song-link">💿 {html.escape(nom_album)}</a>'

    album_list_stats.append({'Album': lien_cliquable, 'Total_Num': tot_jour, 'Daily_Num': daily_jour, 'Diff': daily_jour - daily_veille})

    # --- 💡 NOUVEAU : Prédictions de l'album ---
    alb_pred = df_pred[df_pred['Unique_ID'].isin(uids_album)]
    tot_pred = alb_pred['Prédiction'].sum()
    album_pred_list_stats.append({
        'Album': lien_cliquable_pred, 
        'Streams Actuels ': format_en(tot_jour), 
        'Daily Actuel ': format_en(daily_jour), 
        f'Prédiction (au 31 Déc {date_obj_jour.year})': format_en(tot_pred), 
        'Prediction_Num': tot_pred
    })

    df_alb_hist = df[df['Unique_ID'].isin(uids_album)]
    df_alb_agg = df_alb_hist.groupby('Date').agg({'Streams_num':'sum', 'Daily_num':'sum'}).reset_index().sort_values('Date')
    albums_js_data[i] = {
        'titre': nom_album,
        'dates': df_alb_agg['Date'].tolist(),
        'streams': df_alb_agg['Streams_num'].tolist(),
        'daily': df_alb_agg['Daily_num'].tolist()
    }

    # --- Tracklist classique ---
    df_tracklist = df_jour[df_jour['Unique_ID'].isin(uids_album)].copy()
    if not df_tracklist.empty:
        if not df_affichage_evo.empty:
            df_tracklist = pd.merge(df_tracklist, df_affichage_evo[['Unique_ID', 'Différence']], on='Unique_ID', how='left')
        else:
            df_tracklist['Différence'] = '-'
            
        order_dict = {uid: idx for idx, uid in enumerate(uids_album)}
        df_tracklist['Ordre_Album'] = df_tracklist['Unique_ID'].map(order_dict)
        df_tracklist = df_tracklist.sort_values('Ordre_Album')
        
        df_tracklist['Chanson'] = df_tracklist.apply(lambda r: rendre_cliquable(r, 'Song Title'), axis=1)
        df_tracklist['Total Streams '] = df_tracklist['Streams_num'].apply(format_en)
        df_tracklist['Daily Streams '] = df_tracklist['Daily_num'].apply(format_en)
        df_tracklist['Évolution'] = df_tracklist['Différence'].apply(format_evo)
        
        tbl_html = df_tracklist[['Chanson', 'Total Streams ', 'Daily Streams ', 'Évolution']].to_html(index=False, classes="table-chansons auto-index", escape=False)
    else:
        tbl_html = "<p style='text-align:center; padding: 20px; color: #666;'><em>Aucune chanson de cet album n'est classée aujourd'hui.</em></p>"
    
    html_album_tracklists += f'<div id="tracklist-album-{i}" class="album-tracklist-content" style="display:none;">{tbl_html}</div>\n'

    # --- 💡 NOUVEAU : Tracklist des Prédictions ---
    df_tracklist_pred = df_pred[df_pred['Unique_ID'].isin(uids_album)].copy()
    if not df_tracklist_pred.empty:
        df_tracklist_pred['Ordre_Album'] = df_tracklist_pred['Unique_ID'].map(order_dict)
        df_tracklist_pred = df_tracklist_pred.sort_values('Ordre_Album')
        tbl_pred_html = df_tracklist_pred[['Chanson', 'Streams Actuels ', 'Daily Actuel ', f'Prédiction (au 31 Déc {date_obj_jour.year})']].to_html(index=False, classes="table-chansons auto-index", escape=False)
    else:
        tbl_pred_html = "<p style='text-align:center; padding: 20px; color: #666;'><em>Aucune prédiction disponible.</em></p>"
    
    html_album_pred_tracklists += f'<div id="tracklist-pred-album-{i}" class="album-tracklist-pred-content" style="display:none;">{tbl_pred_html}</div>\n'


df_album_list = pd.DataFrame(album_list_stats).sort_values('Total_Num', ascending=False)
df_album_list['Total Streams '] = df_album_list['Total_Num'].apply(format_en)
df_album_list['Daily Streams '] = df_album_list['Daily_Num'].apply(format_en)
df_album_list['Évolution'] = df_album_list['Diff'].apply(format_evo)
html_tableau_albums_list = df_album_list[['Album', 'Total Streams ', 'Daily Streams ', 'Évolution']].to_html(index=False, classes="table-chansons sortable auto-index", escape=False)

# --- 💡 NOUVEAU : LE GRAPHIQUE VISUEL DES ALBUMS STUDIOS (MODE "ERA") ---
# On relie le nom d'affichage ("Yours Truly") à sa version la plus complète ("Yours Truly (Tenth Anniversary Edition)")
ALBUM_VISUALS = {
    "Yours Truly": {
        "source": "Yours Truly (Tenth Anniversary Edition)", 
        "cover": "https://m.media-amazon.com/images/I/61nIR7pU23L.jpg"
    },
    "My Everything": {
        "source": "My Everything (Tenth Anniversary Edition)", 
        "cover": "https://imusic.b-cdn.net/images/item/original/527/0602537939527.jpg?ariana-grande-2014-my-everything-cd&class=scaled&v=1406816989"
    },
    "Dangerous Woman": {
        "source": "Dangerous Woman (Tenth Anniversary Edition)", 
        "cover": "https://m.media-amazon.com/images/I/71rtbFVgVuL.jpg"
    },
    "Sweetener": {
        "source": "Sweetener", 
        "cover": "https://m.media-amazon.com/images/I/81FH-xfuK5L.jpg"
    },
    "thank u, next": {
        "source": "thank u, next", 
        "cover": "https://i.scdn.co/image/ab67616d0000b27356ac7b86e090f307e218e9c8"
    },
    "Positions": {
        "source": "Positions (Deluxe)", 
        "cover": "https://m.media-amazon.com/images/I/71Jx3DUwN1L.jpg"
    },
    "eternal sunshine": {
        "source": "eternal sunshine deluxe: brighter days ahead", 
        "cover": "https://cdn-images.dzcdn.net/images/cover/0924ef037bd95dc8589af0316f64524b/0x1900-000000-80-0-0.jpg"
    },
    "petal":{
        "source": "petal",
        "cover": "https://static.fnac-static.com/multimedia/Images/FR/NR/81/b7/35/20297601/1541-1/tsp20260513115042/petal.jpg"
    }
}

def format_billions(val):
    if val >= 1_000_000_000:
        return f"{val / 1_000_000_000:.1f}B".replace(".0B", "B")
    else:
        return f"{val / 1_000_000:.1f}M".replace(".0M", "M")

album_keys_list = list(ALBUM_TRACKS.keys())
html_visual_chart = "<div class='album-visual-chart'>"
max_streams_visual = 0
visual_data = []

# On parcourt notre dictionnaire d'Eras
for display_name, config in ALBUM_VISUALS.items():
    source_name = config["source"] # Le nom de la version Deluxe
    cover_url = config["cover"]
    
    # On calcule les streams de la version Deluxe (la version ciblée)
    uids = [resolve_track_id(t) for t in ALBUM_TRACKS[source_name]]
    tot = df_jour[df_jour['Unique_ID'].isin(uids)]['Streams_num'].sum()
    
    if tot > max_streams_visual: max_streams_visual = tot
    
    # L'index permet au clic de rediriger vers le tableau complet de la version Deluxe !
    idx = album_keys_list.index(source_name)
    visual_data.append({'name': display_name, 'total': tot, 'cover': cover_url, 'idx': idx})

# On dessine les barres
# On dessine les barres (Avec calcul mathématique strict en pixels !)
max_bar_height = 450 # La barre la plus haute fera 300 pixels exacts

for d in visual_data:
    # Calcul en pixels stricts pour bloquer l'écrasement CSS
    height_px = int((d['total'] / max_streams_visual) * max_bar_height) if max_streams_visual > 0 else 30
    height_px = max(height_px, 40) # 40px minimum pour qu'on puisse voir l'image
    
    formatted_streams = format_billions(d['total'])
    
    html_visual_chart += f"""
    <div class="avc-bar-container" onclick="afficherDetailsAlbum({d['idx']}, 'perf')">
        <div class="avc-streams">{formatted_streams}</div>
        <div class="avc-bar" style="height: {height_px}px; background-image: url('{d['cover']}');"></div>
        <div class="avc-label">{d['name']}</div>
    </div>
    """
html_visual_chart += "</div>"

# 💡 NOUVEAU : Tableau global des prédictions d'albums
df_album_pred_list = pd.DataFrame(album_pred_list_stats).sort_values('Prediction_Num', ascending=False)
html_tableau_albums_pred_list = df_album_pred_list[['Album', 'Streams Actuels ', 'Daily Actuel ', f'Prédiction (au 31 Déc {date_obj_jour.year})']].to_html(index=False, classes="table-chansons sortable auto-index", escape=False)


# ==========================================
# 3. GRAPHIQUES JSON & MARKET SHARE & PERIODIC
# ==========================================
df_resume_full = pd.read_csv("historique_resume.csv")
df_res_streams = df_resume_full[df_resume_full['Catégorie'] == 'Streams'].copy()
df_res_streams['Date_obj'] = pd.to_datetime(df_res_streams['Date'])
df_res_streams = df_res_streams.sort_values('Date_obj')

# 💡 LA MAGIE : On crée un calendrier COMPLET sans aucun trou (du 9 mai à aujourd'hui)
first_date_overall = df_res_streams['Date_obj'].min()
last_date_overall = df_res_streams['Date_obj'].max()
all_dates = pd.date_range(start=first_date_overall, end=last_date_overall, freq='D')
calendrier_global = all_dates.strftime('%Y-%m-%d').tolist()
dates_js = json.dumps(calendrier_global)

# On aligne les valeurs globales (Total) sur ce calendrier
val_total = df_res_streams['Total'].astype(str).str.replace(',', '').str.replace(' ', '').str.replace('+', '')
df_res_streams['Total_int'] = pd.to_numeric(val_total, errors='coerce').fillna(0).astype(int)
dict_total = dict(zip(df_res_streams['Date'], df_res_streams['Total_int']))
aligned_total = [dict_total.get(d, None) for d in calendrier_global] # 'None' va boucher le trou dans le graph JS
streams_total_js = json.dumps(aligned_total)

# On aligne les valeurs globales (Daily) sur ce calendrier
df_res_daily = df_resume_full[df_resume_full['Catégorie'] == 'Daily'].copy()
df_res_daily['Date_obj'] = pd.to_datetime(df_res_daily['Date'])
val_daily = df_res_daily['Total'].astype(str).str.replace(',', '').str.replace(' ', '').str.replace('+', '')
df_res_daily['Total_int'] = pd.to_numeric(val_daily, errors='coerce').fillna(0).astype(int)
dict_daily = dict(zip(df_res_daily['Date'], df_res_daily['Total_int']))
aligned_daily = [dict_daily.get(d, None) for d in calendrier_global] # 'None' va boucher le trou dans le graph JS
streams_daily_js = json.dumps(aligned_daily)


# --- 💡 CALCUL DES MOIS, ANNÉES & TOP 10 (AVEC SÉLECTEUR D'ANNÉE) ---
first_date_overall = df_res_streams['Date_obj'].min()
months_names = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

years_in_data = sorted(df_res_streams['Date_obj'].dt.year.unique(), reverse=True)
max_year = years_in_data[0]

# Création des options du menu déroulant
select_options = "".join([f"<option value='{y}'>{y}</option>" for y in years_in_data])

html_periodic = f"""
<div class='tracker-container'>
    <div style='position: relative; width: 100%; max-width: 900px; margin: 0 auto 30px auto; display: flex; align-items: center;'>
        <div style='flex: 1;'></div>
        <h3 style='color:#257059; text-align:center; font-size: 1.5em; margin: 0; flex: 2;'>🗓️ Periodic Streams Tracker</h3>
        <div style='flex: 1; text-align: right;'>
            <select id='yearSelector' class='invisible-select' onchange='changeDashboardYear(this.value)' title='Changer d année'>
                {select_options}
            </select>
        </div>
    </div>
"""

html_top10_container = "<div class='top10-global-container'>"

for y in years_in_data:
    display_style = "flex" if y == max_year else "none"
    
    # ----------------------------------------
    # 1. LE CALENDRIER POUR L'ANNÉE y
    # ----------------------------------------
    html_periodic += f"<div id='tracker-year-{y}' class='year-tracker-block' style='display: {display_style}; gap: 40px; justify-content: center; width: 100%; max-width: 900px; flex-wrap: wrap; margin-bottom: 30px;'>"
    
    month_data = {}
    for m in range(1, 13):
        df_m = df_res_streams[(df_res_streams['Date_obj'].dt.year == y) & (df_res_streams['Date_obj'].dt.month == m)]
        if df_m.empty:
            if datetime(y, m, 1) < datetime(first_date_overall.year, first_date_overall.month, 1):
                val = "No data"
            else:
                val = "-"
            is_partial = False
        else:
            first_row = df_m.iloc[0]
            last_row = df_m.iloc[-1]
            if m == 1:
                prev_y, prev_m = y - 1, 12
            else:
                prev_y, prev_m = y, m - 1
            df_prev_m = df_res_streams[(df_res_streams['Date_obj'].dt.year == prev_y) & (df_res_streams['Date_obj'].dt.month == prev_m)]
            
            if not df_prev_m.empty:
                last_day_prev = df_prev_m.iloc[-1]
                gain = last_row['Total_int'] - last_day_prev['Total_int']
                is_partial = False
            else:
                first_date_str = first_row['Date']
                first_daily = dict_daily.get(first_date_str, 0)
                gain = last_row['Total_int'] - first_row['Total_int'] + first_daily
                is_partial = True 
            
            val = f"+{format_en(gain)}"
            
        month_data[m] = {'val': val, 'partial': is_partial}

    html_periodic += "<div style='display: flex; flex-direction: column; gap: 12px; flex: 1; min-width: 300px;'>"
    for m in range(1, 7):
        partial_str = " <span style='font-size: 0.7em; color:#888; font-weight:normal;'>(partial)</span>" if month_data[m]['partial'] else ""
        html_periodic += f"<div class='tracker-row'><div class='tracker-label'>{months_names[m]}{partial_str}</div><div class='tracker-value'>{month_data[m]['val']}</div></div>"
    html_periodic += "</div>"
    
    html_periodic += "<div style='display: flex; flex-direction: column; gap: 12px; flex: 1; min-width: 300px;'>"
    for m in range(7, 13):
        partial_str = " <span style='font-size: 0.7em; color:#888; font-weight:normal;'>(partial)</span>" if month_data[m]['partial'] else ""
        html_periodic += f"<div class='tracker-row'><div class='tracker-label'>{months_names[m]}{partial_str}</div><div class='tracker-value'>{month_data[m]['val']}</div></div>"
    html_periodic += "</div>"
    
    df_y = df_res_streams[df_res_streams['Date_obj'].dt.year == y]
    if not df_y.empty:
        first_row_y = df_y.iloc[0]
        last_row_y = df_y.iloc[-1]
        df_prev_y = df_res_streams[df_res_streams['Date_obj'].dt.year == y - 1]
        
        if not df_prev_y.empty:
            last_day_prev_y = df_prev_y.iloc[-1]
            gain_y = last_row_y['Total_int'] - last_day_prev_y['Total_int']
            since_str = ""
        else:
            first_date_str = first_row_y['Date']
            first_daily = dict_daily.get(first_date_str, 0)
            gain_y = last_row_y['Total_int'] - first_row_y['Total_int'] + first_daily
            since_str = f"<div class='total-since'>Year {y} (Since {first_date_str})</div>"
            
        html_periodic += f"""
        <div class="tracker-total-container" style="width: 100%;">
            <div style="display: flex; flex-direction: column; align-items: center;">
                <div class="tracker-total-label">total</div>
                <div style="font-weight: 900; font-size: 1.5em; margin-top: 5px; color: #222;">{y}</div>
            </div>
            <div class="tracker-total-value">+{format_en(gain_y)}{since_str}</div>
        </div>
        """
    html_periodic += "</div>" # Fin du tracker de l'année y

    # ----------------------------------------
    # 2. LES TOP 10 POUR L'ANNÉE y
    # ----------------------------------------
    df_year_songs = df[df['Date_obj'].dt.year == y]
    html_top10_container += f"<div id='top10-year-{y}' class='year-top10-block' style='display: {display_style}; gap: 20px; justify-content: center; flex-wrap: wrap; width: 100%; margin: 0 auto;'>"
    
    if not df_year_songs.empty:
        # TOP DE L'ANNÉE
        df_prev_year_songs = df[df['Date_obj'].dt.year == y - 1]
        dict_prev_year = {}
        if not df_prev_year_songs.empty:
            last_day_prev_y = df_prev_year_songs['Date'].max()
            df_last_prev_y = df_prev_year_songs[df_prev_year_songs['Date'] == last_day_prev_y]
            dict_prev_year = dict(zip(df_last_prev_y['Unique_ID'], df_last_prev_y['Streams_num']))

        gains_y = []
        for uid, grp in df_year_songs.groupby('Unique_ID'):
            grp = grp.sort_values('Date_obj')
            total_actuel = grp['Streams_num'].iloc[-1]
            if uid in dict_prev_year:
                gain = total_actuel - dict_prev_year[uid]
            else:
                gain = total_actuel - grp['Streams_num'].iloc[0] + grp['Daily_num'].iloc[0]
            gains_y.append({'uid': uid, 'titre': grp['Song Title'].iloc[0], 'gain': gain})
            
        df_top_y = pd.DataFrame(gains_y).sort_values('gain', ascending=False).head(10)
        top10_y_html = f"<div class='top10-card'><h3 class='top10-title'>🏆 Top 10 - Year {y}</h3>"
        for idx, row in enumerate(df_top_y.to_dict('records')):
            titre_lien = rendre_cliquable(row, 'titre', 'uid')
            top10_y_html += f"<div class='top10-item'><span class='top10-rank'>{idx+1}.</span><span class='top10-song'>{titre_lien}</span><span class='top10-streams'>+{format_en(row['gain'])}</span></div>"
        top10_y_html += "</div>"

        # TOP DU DERNIER MOIS DISPONIBLE DANS L'ANNÉE y
        last_month = df_year_songs['Date_obj'].dt.month.max()
        month_name = months_names[last_month]
        df_month_songs = df_year_songs[df_year_songs['Date_obj'].dt.month == last_month]
        
        prev_m_year, prev_m_month = (y - 1, 12) if last_month == 1 else (y, last_month - 1)
        df_prev_month = df[(df['Date_obj'].dt.year == prev_m_year) & (df['Date_obj'].dt.month == prev_m_month)]
        dict_prev_month = {}
        if not df_prev_month.empty:
            last_day_prev = df_prev_month['Date'].max()
            df_last_prev = df_prev_month[df_prev_month['Date'] == last_day_prev]
            dict_prev_month = dict(zip(df_last_prev['Unique_ID'], df_last_prev['Streams_num']))

        gains_m = []
        for uid, grp in df_month_songs.groupby('Unique_ID'):
            grp = grp.sort_values('Date_obj')
            total_actuel = grp['Streams_num'].iloc[-1]
            if uid in dict_prev_month:
                gain = total_actuel - dict_prev_month[uid]
            else:
                gain = total_actuel - grp['Streams_num'].iloc[0] + grp['Daily_num'].iloc[0]
            gains_m.append({'uid': uid, 'titre': grp['Song Title'].iloc[0], 'gain': gain})
            
        df_top_m = pd.DataFrame(gains_m).sort_values('gain', ascending=False).head(10)
        top10_m_html = f"<div class='top10-card'><h3 class='top10-title'>📅 Top 10 - {month_name} {y}</h3>"
        for idx, row in enumerate(df_top_m.to_dict('records')):
            titre_lien = rendre_cliquable(row, 'titre', 'uid')
            top10_m_html += f"<div class='top10-item'><span class='top10-rank'>{idx+1}.</span><span class='top10-song'>{titre_lien}</span><span class='top10-streams'>+{format_en(row['gain'])}</span></div>"
        top10_m_html += "</div>"
        
        html_top10_container += top10_m_html + top10_y_html

    html_top10_container += "</div>" # fin du bloc year

html_periodic += "</div>" # Fin globale
html_top10_container += "</div>"

top_10 = df_jour.sort_values('Daily_num', ascending=False).head(10)
others_daily = int(df_jour.sort_values('Daily_num', ascending=False).iloc[10:]['Daily_num'].sum())
market_labels = top_10['Song Title'].tolist() + ["Others"]
market_data = [int(x) for x in top_10['Daily_num'].tolist()] + [others_daily]
market_labels_js = json.dumps(market_labels)
market_data_js = json.dumps(market_data)

historique_chansons = {}
for uid in df['Unique_ID'].unique():
    df_chanson = df[df['Unique_ID'] == uid].sort_values('Date')
    df_chanson['Daily_7d'] = df_chanson['Daily_num'].rolling(window=7, min_periods=1).mean().round(0).astype(int)
    historique_chansons[uid] = {
        'titre': df_chanson.iloc[0]['Song Title'],
        'dates': df_chanson['Date'].tolist(),
        'streams': df_chanson['Streams_num'].tolist(),
        'daily': df_chanson['Daily_num'].tolist(),
        'daily_7d': df_chanson['Daily_7d'].tolist()
    }
historique_chansons_js = json.dumps(historique_chansons)
albums_js_data_json = json.dumps(albums_js_data)


# ==========================================
# 4. SPOTIFY CHARTS MANUEL
# ==========================================
html_spotify_daily_songs = ""
if os.path.exists("spotify_daily_songs.csv"):
    df_sc = pd.read_csv("spotify_daily_songs.csv", dtype=str, encoding='utf-8-sig').fillna('-')
    if 'Artist' in df_sc.columns:
        df_sc = df_sc[df_sc['Artist'].str.contains('Ariana', case=False, na=False)]
        
        if not df_sc.empty:
            html_spotify_daily_songs += "<div class='sc-cards-grid'>"
            for idx, row in df_sc.iterrows():
                trend = str(row.get('Trend', '-'))
                trend_upper = trend.upper() # On met en majuscules pour éviter les bugs (New, new, NEW...)
                
                trend_class = "sc-neutral"
                if 'NEW' in trend_upper or 'RE-ENTRY' in trend_upper: 
                    trend_class = "sc-new"
                elif '↑' in trend or '+' in trend: 
                    trend_class = "sc-up"
                elif '↓' in trend or '-' in trend: 
                    trend_class = "sc-down"
                
                track_name = row.get('Track', '-')
                df_chanson_hist = df[df['Song Title'] == track_name]
                first_entry = "-"
                if not df_chanson_hist.empty:
                    first_entry = df_chanson_hist['Date'].min()

                html_spotify_daily_songs += f"""
                <div class="sc-ariana-card">
                    <div class="sc-card-main">
                        <img src="{row.get('Image_URL', '')}" class="sc-ariana-img-large" onerror="this.src='https://upload.wikimedia.org/wikipedia/commons/8/89/Portrait_Placeholder.png';">
                        
                        <div class="sc-card-info">
                            <div class="sc-ariana-rank">#{row.get('Rank', '-')} <span class="sc-trend {trend_class}">{trend}</span></div>
                            <div class="sc-ariana-track">{html.escape(track_name)}</div>
                            <div class="sc-ariana-streams">{format_en(row.get('Streams', '-'))} streams</div>
                            
                            <div class="sc-ariana-stats">
                                <div class="sc-astat"><span class="sc-alab">Peak</span><span class="sc-aval">{row.get('Peak', '-')}</span></div>
                                <div class="sc-astat"><span class="sc-alab">Prev</span><span class="sc-aval">{row.get('Prev', '-')}</span></div>
                                <div class="sc-astat"><span class="sc-alab">Streak</span><span class="sc-aval">{row.get('Streak', '-')} days</span></div>
                                <div class="sc-astat"><span class="sc-alab">Days on chart</span><span class="sc-aval">{row.get('Total days on chart', '-')} days</span></div>
                            </div>
                            
                            <div class="sc-toggle" onclick="toggleDetails('daily_{idx}', this)">More ⌄</div>
                        </div>
                    </div>
                    
                    <div class="sc-details" id="sc-detail-daily_{idx}">
                        <div class="sc-grid">
                            <div><strong>First entry date (History)</strong></div><div>{first_entry}</div>
                            <div><strong>Release Date</strong></div><div>{row.get('Release Date', '-')}</div>
                            <div><strong>Producers</strong></div><div>{html.escape(row.get('Producers', '-'))}</div>
                            <div><strong>Songwriters</strong></div><div><span style="text-decoration: underline;">{html.escape(row.get('Songwriters', '-'))}</span></div>
                            <div><strong>Source / Label</strong></div><div>{html.escape(row.get('Source', '-'))}</div>
                        </div>
                    </div>
                </div>
                """
            html_spotify_daily_songs += "</div>"
        else:
            html_spotify_daily_songs += "<p style='text-align:center;'>No Ariana Grande songs found in the CSV for today.</p>"
    else:
        html_spotify_daily_songs += "<p style='text-align:center;'>Error: The CSV format doesn't match the official Spotify Charts export.</p>"
else:
    html_spotify_daily_songs = "<p style='text-align:center; padding: 20px; color:#666;'><em>Create a <b>spotify_daily_songs.csv</b> file to activate this tab!</em></p>"

# --- SPOTIFY CHARTS MANUEL : WEEKLY SONGS ---
html_spotify_weekly_songs = ""
if os.path.exists("spotify_weekly_songs.csv"):
    df_sc_ws = pd.read_csv("spotify_weekly_songs.csv", dtype=str, encoding='utf-8-sig').fillna('-')
    if 'Artist' in df_sc_ws.columns:
        df_sc_ws = df_sc_ws[df_sc_ws['Artist'].str.contains('Ariana', case=False, na=False)]
        
        if not df_sc_ws.empty:
            html_spotify_weekly_songs += "<div class='sc-cards-grid'>"
            for idx, row in df_sc_ws.iterrows():
                trend = str(row.get('Trend', '-'))
                trend_upper = trend.upper() # On met en majuscules pour éviter les bugs (New, new, NEW...)
                
                trend_class = "sc-neutral"
                if 'NEW' in trend_upper or 'RE-ENTRY' in trend_upper: 
                    trend_class = "sc-new"
                elif '↑' in trend or '+' in trend: 
                    trend_class = "sc-up"
                elif '↓' in trend or '-' in trend: 
                    trend_class = "sc-down"
                
                track_name = row.get('Track', '-')

                html_spotify_weekly_songs += f"""
                <div class="sc-ariana-card">
                    <div class="sc-card-main">
                        <img src="{row.get('Image_URL', '')}" class="sc-ariana-img-large" onerror="this.src='https://upload.wikimedia.org/wikipedia/commons/8/89/Portrait_Placeholder.png';">
                        
                        <div class="sc-card-info">
                            <div class="sc-ariana-rank">#{row.get('Rank', '-')} <span class="sc-trend {trend_class}">{trend}</span></div>
                            <div class="sc-ariana-track">{html.escape(track_name)}</div>
                            <div class="sc-ariana-streams">{format_en(row.get('Streams', '-'))} streams</div>
                            
                            <div class="sc-ariana-stats">
                                <div class="sc-astat"><span class="sc-alab">Peak</span><span class="sc-aval">{row.get('Peak', '-')}</span></div>
                                <div class="sc-astat"><span class="sc-alab">Prev</span><span class="sc-aval">{row.get('Prev', '-')}</span></div>
                                <div class="sc-astat"><span class="sc-alab">Streak</span><span class="sc-aval">{row.get('Streak', '-')} weeks</span></div>
                                <div class="sc-astat"><span class="sc-alab">Weeks on chart</span><span class="sc-aval">{row.get('Total weeks on chart', '-')} weeks</span></div>
                            </div>
                            
                            <div class="sc-toggle" onclick="toggleDetails('weekly_s_{idx}', this)">More ⌄</div>
                        </div>
                    </div>
                    
                    <div class="sc-details" id="sc-detail-weekly_s_{idx}">
                        <div class="sc-grid">
                            <div><strong>Release Date</strong></div><div>{row.get('Release Date', '-')}</div>
                            <div><strong>First entry date</strong></div><div>{row.get('First entry date', '-')}</div>
                            <div><strong>First entry position</strong></div><div>{row.get('First entry position', '-')}</div>
                            <div><strong>Total weeks on chart</strong></div><div>{row.get('Total weeks on chart', '-')}</div>
                            <div><strong>Producers</strong></div><div>{html.escape(row.get('Producers', '-'))}</div>
                            <div><strong>Songwriters</strong></div><div><span style="text-decoration: underline;">{html.escape(row.get('Songwriters', '-'))}</span></div>
                            <div><strong>Source / Label</strong></div><div>{html.escape(row.get('Source', '-'))}</div>
                        </div>
                    </div>
                </div>
                """
            html_spotify_weekly_songs += "</div>"
        else:
            html_spotify_weekly_songs += "<p style='text-align:center;'>No Ariana Grande songs found in the CSV for this week.</p>"
    else:
        html_spotify_weekly_songs += "<p style='text-align:center;'>Error: The CSV format doesn't match.</p>"
else:
    html_spotify_weekly_songs = "<p style='text-align:center; padding: 20px; color:#666;'><em>Create a <b>spotify_weekly_songs.csv</b> file to activate this tab!</em></p>"

# --- SPOTIFY CHARTS MANUEL : WEEKLY ALBUMS ---
html_spotify_weekly_albums = ""
if os.path.exists("spotify_weekly_albums.csv"):
    df_sc_wa = pd.read_csv("spotify_weekly_albums.csv", dtype=str, encoding='utf-8-sig').fillna('-')
    if 'Artist' in df_sc_wa.columns:
        df_sc_wa = df_sc_wa[df_sc_wa['Artist'].str.contains('Ariana', case=False, na=False)]
        
        if not df_sc_wa.empty:
            html_spotify_weekly_albums += "<div class='sc-cards-grid'>"
            for idx, row in df_sc_wa.iterrows():
                trend = str(row.get('Trend', '-'))
                trend_upper = trend.upper() # On met en majuscules pour éviter les bugs (New, new, NEW...)
                
                trend_class = "sc-neutral"
                if 'NEW' in trend_upper or 'RE-ENTRY' in trend_upper: 
                    trend_class = "sc-new"
                elif '↑' in trend or '+' in trend: 
                    trend_class = "sc-up"
                elif '↓' in trend or '-' in trend: 
                    trend_class = "sc-down"
                
                # C'est un album, donc la colonne s'appelle "Album" et il n'y a pas de Streams
                album_name = row.get('Album', '-')

                html_spotify_weekly_albums += f"""
                <div class="sc-ariana-card">
                    <div class="sc-card-main">
                        <img src="{row.get('Image_URL', '')}" class="sc-ariana-img-large" onerror="this.src='https://upload.wikimedia.org/wikipedia/commons/8/89/Portrait_Placeholder.png';">
                        
                        <div class="sc-card-info">
                            <div class="sc-ariana-rank">#{row.get('Rank', '-')} <span class="sc-trend {trend_class}">{trend}</span></div>
                            <div class="sc-ariana-track">{html.escape(album_name)}</div>
                            <div class="sc-ariana-streams" style="visibility: hidden;">- streams</div> <!-- Garde l'alignement sans afficher -->
                            
                            <div class="sc-ariana-stats">
                                <div class="sc-astat"><span class="sc-alab">Peak</span><span class="sc-aval">{row.get('Peak', '-')}</span></div>
                                <div class="sc-astat"><span class="sc-alab">Prev</span><span class="sc-aval">{row.get('Prev', '-')}</span></div>
                                <div class="sc-astat"><span class="sc-alab">Streak</span><span class="sc-aval">{row.get('Streak', '-')} weeks</span></div>
                                <div class="sc-astat"><span class="sc-alab">Weeks on chart</span><span class="sc-aval">{row.get('Total weeks on chart', '-')} weeks</span></div>
                            </div>
                            
                            <div class="sc-toggle" onclick="toggleDetails('weekly_a_{idx}', this)">More ⌄</div>
                        </div>
                    </div>
                    
                    <div class="sc-details" id="sc-detail-weekly_a_{idx}">
                        <div class="sc-grid">
                            <div><strong>Release Date</strong></div><div>{row.get('Release Date', '-')}</div>
                            <div><strong>First entry date</strong></div><div>{row.get('First entry date', '-')}</div>
                            <div><strong>First entry position</strong></div><div>{row.get('First entry position', '-')}</div>
                            <div><strong>Source / Label</strong></div><div>{html.escape(row.get('Source', '-'))}</div>
                        </div>
                    </div>
                </div>
                """
            html_spotify_weekly_albums += "</div>"
        else:
            html_spotify_weekly_albums += "<p style='text-align:center;'>No Ariana Grande albums found in the CSV for this week.</p>"
    else:
        html_spotify_weekly_albums += "<p style='text-align:center;'>Error: The CSV format doesn't match.</p>"
else:
    html_spotify_weekly_albums = "<p style='text-align:center; padding: 20px; color:#666;'><em>Create a <b>spotify_weekly_albums.csv</b> file to activate this tab!</em></p>"


# --- SPOTIFY CHARTS MANUEL : ARTISTS (DAILY & WEEKLY COMBINÉS) ---
html_spotify_artists = "<div style='display: flex; gap: 30px; justify-content: center; flex-wrap: wrap; margin-top: 20px;'>"

if os.path.exists("spotify_artists.csv"):
    df_art = pd.read_csv("spotify_artists.csv", dtype=str, encoding='utf-8-sig').fillna('-')
    
    for idx, row in df_art.iterrows():
        typ = row.get('Type', 'Unknown')
        titre_carte = f"{typ} Top Artist"
        label_streak = "days" if typ.lower() == "daily" else "weeks"
        
        rank = row.get('Rank', '-')
        prev = row.get('Prev', '-')
        peak = row.get('Peak', '-')
        streak = row.get('Streak', '-')
        trend = str(row.get('Trend', '-'))
        trend_upper = trend.upper()

        trend_class = "sc-neutral"
        if 'NEW' in trend_upper or 'RE-ENTRY' in trend_upper: 
            trend_class = "sc-new"
        elif '↑' in trend_upper or '+' in trend_upper: 
            trend_class = "sc-up"
        elif '↓' in trend_upper or '-' in trend_upper: 
            trend_class = "sc-down"

        # Image fixe de l'artiste 
        img_url = "https://upload.wikimedia.org/wikipedia/en/thumb/3/3e/Ariana_Grande_-_Petal.png/250px-Ariana_Grande_-_Petal.png"
        
        html_spotify_artists += f"""
        <div class='sc-ariana-card' style='flex: 1; min-width: 350px; max-width: 500px;'>
            <h3 style='text-align: center; color: #257059; margin-top: 0; border-bottom: 2px dashed #eaeaea; padding-bottom: 10px;'>{titre_carte}</h3>
            <div class="sc-card-main" style="margin-top: 15px;">
                <img src="{img_url}" class="sc-ariana-img-large" style="width: 130px; height: 130px; min-height: 130px;">
                
                <div class="sc-card-info" style="min-width: 0; padding: 0;">
                    <div class="sc-ariana-rank">#{rank} <span class="sc-trend {trend_class}">{trend}</span></div>
                    <div class="sc-ariana-track" style="font-size: 1.4em;">Ariana Grande</div>
                    
                    <div class="sc-ariana-stats" style="margin-top: 15px; padding: 10px; gap: 5px;">
                        <div class="sc-astat"><span class="sc-alab">Peak</span><span class="sc-aval">{peak}</span></div>
                        <div class="sc-astat"><span class="sc-alab">Prev</span><span class="sc-aval">{prev}</span></div>
                        <div class="sc-astat"><span class="sc-alab">Streak</span><span class="sc-aval" style="font-size:1.1em;">{streak} <span style="font-size:0.5em; font-weight:normal;">{label_streak}</span></span></div>
                    </div>
                    <div class="sc-toggle" onclick="toggleDetails('art_{idx}', this)" style="margin-top: 5px;">More ⌄</div>
                </div>
            </div>
            
            <div class="sc-details" id="sc-detail-art_{idx}" style="padding: 15px; margin-top: 15px;">
                <div class="sc-grid" style="grid-template-columns: 150px 1fr;">
                    <div><strong>First entry date</strong></div><div>{row.get('First entry date', '-')}</div>
                    <div><strong>First entry position</strong></div><div>#{row.get('First entry position', '-')}</div>
                </div>
            </div>
        </div>
        """
else:
    html_spotify_artists += "<p style='text-align:center; margin-top:20px; color:#999; width: 100%;'><em>Create a <b>spotify_artists.csv</b> file to display the Artist rankings!</em></p>"

html_spotify_artists += "</div>"


# ==========================================
# 5. DONNÉES ARTISTE & LISTENERS
# ==========================================
df_resume_jour = df_resume_full[df_resume_full['Date'] == df_resume_full['Date'].max()].drop(columns=['Date', 'Catégorie', 'YearMonth', 'Year', 'Total_int', 'Date_obj'], errors='ignore')
for col in df_resume_jour.columns:
    df_resume_jour[col] = df_resume_jour[col].apply(format_en)
df_resume_jour.insert(0, 'Catégorie', ['Streams', 'Daily', 'Tracks'][:len(df_resume_jour)])
html_tableau_resume = df_resume_jour.to_html(index=False, classes="table-chansons")

df_list_full = pd.read_csv("historique_ariana_listeners.csv")
df_list_full_sorted = df_list_full.sort_values('Date').copy()
df_list_full_sorted['Date_obj'] = pd.to_datetime(df_list_full_sorted['Date'])
df_list_full_sorted['Listeners_clean'] = df_list_full_sorted['Listeners'].astype(str).str.replace(',', '').str.replace(' ', '')
df_list_full_sorted['Listeners_int'] = pd.to_numeric(df_list_full_sorted['Listeners_clean'], errors='coerce').fillna(0).astype(int)

# 💡 NOUVEAU : Calendrier continu des Listeners
min_l_date = df_list_full_sorted['Date_obj'].min()
max_l_date = df_list_full_sorted['Date_obj'].max()
cal_list = pd.date_range(start=min_l_date, end=max_l_date, freq='D').strftime('%Y-%m-%d').tolist()

dict_listeners = dict(zip(df_list_full_sorted['Date'], df_list_full_sorted['Listeners_int']))
aligned_listeners = [dict_listeners.get(d, None) for d in cal_list] # Remplit avec des 'null' les trous !

list_dates_js = json.dumps(cal_list)
list_vals_js = json.dumps(aligned_listeners)

df_list_jour = df_list_full[df_list_full['Date'] == df_list_full['Date'].max()].iloc[0]
listeners_actuel = format_en(df_list_jour['Listeners'])
listeners_peak_rank = str(df_list_jour['Peak'])
listeners_peak_val = format_en(df_list_jour['PkListeners'])
listeners_current_rank = str(df_list_jour['#']) if '#' in df_list_jour else "?"
try:
    daily_int = int(float(str(df_list_jour['Daily +/-']).replace(',', '').replace(' ', '').replace('+', '')))
    listeners_daily_str = f"+{format_en(daily_int)}" if daily_int > 0 else format_en(daily_int)
except:
    listeners_daily_str = str(df_list_jour['Daily +/-'])

df_classement = pd.read_csv("classement_listeners_jour.csv")
if all(col in df_classement.columns for col in ['Listeners', 'PkListeners']):
    df_classement['PkListeners'] = df_classement.apply(lambda r: f"<b>{format_en(r['PkListeners'])}</b>" if clean_compare(r['Listeners'], r['PkListeners']) else format_en(r['PkListeners']), axis=1)
if all(col in df_classement.columns for col in ['#', 'Peak']):
    df_classement['Peak'] = df_classement.apply(lambda r: f"<b>{format_en(r['Peak'])}</b>" if clean_compare(r['#'], r['Peak']) else format_en(r['Peak']), axis=1)

if 'Listeners' in df_classement.columns: df_classement['Listeners'] = df_classement['Listeners'].apply(format_en)
if 'Daily +/-' in df_classement.columns: df_classement['Daily +/-'] = df_classement['Daily +/-'].apply(format_evo)
html_tableau_classement = df_classement.to_html(index=False, classes="table-chansons table-listeners sortable", escape=False)

html_listeners_grid = f"""
<div style="display: flex; flex-direction: column; gap: 20px; width: 100%;">
    <div style="display: flex; gap: 20px; flex-wrap: wrap;">
        <div class="stat-card"><h4>Current Listeners</h4><p>{listeners_actuel}</p></div>
        <div class="stat-card"><h4>Daily Trend</h4><p>{listeners_daily_str}</p></div>
        <div class="stat-card"><h4>Current Rank</h4><p>#{listeners_current_rank}</p></div>
    </div>
    <div style="display: flex; gap: 20px; flex-wrap: wrap;">
        <div class="stat-card"><h4>Peak Listeners</h4><p>{listeners_peak_val}</p></div>
        <div class="stat-card"><h4>Peak Rank</h4><p>#{listeners_peak_rank}</p></div>
    </div>
</div>
"""

# --- 💡 NOUVEAU : LOGIQUE DU NEWS FEED (TIMELINE GROUPÉE & AMÉLIORÉE) ---
news_items = []

# Image par défaut pour Ariana
default_img = "https://i.scdn.co/image/ab6761610000e5ebcdce7620dc940db079bf4952"

# 0. SÉCURITÉ : Dictionnaire local pour les pochettes de la timeline
album_covers_news = {
    "Yours Truly": "https://m.media-amazon.com/images/I/61nIR7pU23L.jpg",
    "Christmas Kisses": "https://m.media-amazon.com/images/I/71D0YnO2L1L.jpg",
    "My Everything": "https://imusic.b-cdn.net/images/item/original/527/0602537939527.jpg",
    "Christmas & Chill": "https://m.media-amazon.com/images/I/81xU-yq4KcL.jpg",
    "Dangerous Woman": "https://m.media-amazon.com/images/I/71rtbFVgVuL.jpg",
    "Sweetener": "https://m.media-amazon.com/images/I/81FH-xfuK5L.jpg",
    "thank u, next": "https://i.scdn.co/image/ab67616d0000b27356ac7b86e090f307e218e9c8",
    "Positions": "https://m.media-amazon.com/images/I/71Jx3DUwN1L.jpg",
    "eternal sunshine": "https://cdn-images.dzcdn.net/images/cover/0924ef037bd95dc8589af0316f64524b/0x1900-000000-80-0-0.jpg",
    "petal": "https://static.fnac-static.com/multimedia/Images/FR/NR/81/b7/35/20297601/1541-1/tsp20260513115042/petal.jpg"
}
track_to_cover_news = {}
for album_name, tracks in ALBUM_TRACKS.items():
    base_name = album_name.replace(" (Deluxe)", "").replace(" (Tenth Anniversary Edition)", "").replace(" deluxe: brighter days ahead", "")
    cover = album_covers_news.get(base_name, default_img)
    for t in tracks:
        track_to_cover_news[resolve_track_id(t)] = cover

# 1. Analyse des Listeners sur les 15 derniers jours
df_list_news = df_list_full_sorted.sort_values('Date', ascending=False)

def safe_rank(val):
    try:
        return int(str(val).replace('#', '').replace(',', '').strip())
    except:
        return 999999

# 💡 NOUVEAU : On charge le classement du jour pour trouver les victimes d'Ariana !
df_class_actuel = pd.DataFrame()
if os.path.exists("classement_listeners_jour.csv"):
    df_class_actuel = pd.read_csv("classement_listeners_jour.csv")
    if '#' in df_class_actuel.columns:
        df_class_actuel['#'] = pd.to_numeric(df_class_actuel['#'], errors='coerce')

for i in range(min(15, len(df_list_news)-1)):
    list_act = df_list_news.iloc[i]
    list_vei = df_list_news.iloc[i+1]
    
    l_curr = int(str(list_act['Listeners']).replace(',','').replace(' ',''))
    l_prev = int(str(list_vei['Listeners']).replace(',','').replace(' ',''))
    l_peak = int(str(list_act['PkListeners']).replace(',','').replace(' ',''))
    
    r_curr = safe_rank(list_act.get('#', ''))
    r_prev = safe_rank(list_vei.get('#', ''))
    
    date_disp = datetime.strptime(list_act['Date'], "%Y-%m-%d").strftime("%b %d, %Y")
    
    if l_curr >= l_peak and l_curr > l_prev:
        news_items.append({
            "date": date_disp, "type": "peak", "icon": "👑",
            "text": f"New all-time peak of <b>{format_en(l_curr)}</b> Monthly Listeners! 🌍"
        })
        
    if (l_curr // 1_000_000) > (l_prev // 1_000_000):
        news_items.append({
            "date": date_disp, "type": "global", "icon": "🌍",
            "text": f"Surpassed <b>{l_curr // 1_000_000} Million</b> Monthly Listeners! 📈"
        })
        
    if (l_curr - l_prev) >= 200_000:
        gain = l_curr - l_prev
        news_items.append({
            "date": date_disp, "type": "listeners", "icon": "👥",
            "text": f"Massive update! Ariana gained <b>+{format_en(gain)}</b> Monthly Listeners in a single day!"
        })

    # 💡 NOUVEAU : Notification avec le nom de l'artiste dépassé !
    if r_curr < r_prev and r_curr > 0 and r_prev != 999999:
        gained_spots = r_prev - r_curr
        spot_text = "spot" if gained_spots == 1 else "spots"
        
        # Le robot cherche l'artiste qui se trouve juste derrière elle maintenant
        surpassed_text = ""
        if not df_class_actuel.empty:
            artiste_battu = df_class_actuel[df_class_actuel['#'] == (r_curr + 1)]
            if not artiste_battu.empty:
                nom_artiste = artiste_battu.iloc[0]['Artist']
                surpassed_text = f", surpassing <b>{html.escape(nom_artiste)}</b>"
                
        news_items.append({
            "date": date_disp, "type": "rank_up", "icon": "⭐",
            "text": f"Ariana moved up <b>{gained_spots} {spot_text}</b> to become the <b>#{r_curr}</b> most listened artist in the world{surpassed_text}! 🎉"
        })

# 💡 LES PRÉ-CALCULS QUI AVAIENT DISPARU SONT DE RETOUR ICI :
album_keys_list = list(ALBUM_TRACKS.keys())
album_history = {}
for nom_album, tracks in ALBUM_TRACKS.items():
    uids = [resolve_track_id(t) for t in tracks]
    df_a = df[df['Unique_ID'].isin(uids)].groupby('Date').agg({'Streams_num':'sum', 'Daily_num':'sum'})
    album_history[nom_album] = df_a

pivot_daily = df.pivot(index='Date', columns='Unique_ID', values='Daily_num').fillna(0)
global_daily_series = df.groupby('Date')['Daily_num'].sum()

# 2. Analyse des Streams (Global, Albums & Chansons) sur les 15 derniers jours !
for i in range(min(15, len(dates)-1)):
    d_actuel = dates[i]
    d_veille = dates[i+1]
    df_actuel = df[df['Date'] == d_actuel]
    df_veille = df[df['Date'] == d_veille]
    date_disp = datetime.strptime(d_actuel, "%Y-%m-%d").strftime("%b %d, %Y")
    curr_date_obj = datetime.strptime(d_actuel, "%Y-%m-%d")
    
    # Cap Global
    tot_actuel = df_actuel['Streams_num'].sum()
    tot_veille = df_veille['Streams_num'].sum()
    if (tot_actuel // 1_000_000_000) > (tot_veille // 1_000_000_000):
        val = int(tot_actuel // 1_000_000_000)
        news_items.append({
            "date": date_disp, "type": "global", "icon": "🌌",
            "text": f"The entire catalog surpassed <b>{val} BILLION</b> streams! ✨"
        })
        
    # PEAK GLOBAL (Meilleur score quotidien du catalogue)
    g_act_daily = global_daily_series.loc[d_actuel]
    g_past = global_daily_series[global_daily_series.index < d_actuel]
    if not g_past.empty:
        higher_past = g_past[g_past >= g_act_daily]
        if higher_past.empty:
            news_items.append({"date": date_disp, "type": "global_peak", "icon": "👑", "text": f"The entire catalog reached a new all-time tracking peak of <b>{format_en(g_act_daily)}</b> daily streams! 🌌"})
        else:
            last_higher_date = higher_past.index.max()
            days_since = (curr_date_obj - datetime.strptime(last_higher_date, "%Y-%m-%d")).days
            if days_since >= 25: 
                last_d = datetime.strptime(last_higher_date, '%Y-%m-%d').strftime('%b %d, %Y')
                news_items.append({"date": date_disp, "type": "global_peak", "icon": "📈", "text": f"The entire catalog reached <b>{format_en(g_act_daily)}</b> daily streams, its highest since {last_d}! 🌌"})

    # 💽 ANALYSE DES ALBUMS (Caps et Peaks)
    for nom_album, df_a in album_history.items():
        if d_actuel in df_a.index and d_veille in df_a.index:
            s_act = df_a.loc[d_actuel, 'Streams_num']
            d_act = df_a.loc[d_actuel, 'Daily_num']
            s_vei = df_a.loc[d_veille, 'Streams_num']
            
            idx_alb = album_keys_list.index(nom_album)
            nom_alb_escape = html.escape(nom_album)
            link_alb = f"<a href=\"javascript:void(0)\" onclick=\"afficherDetailsAlbum({idx_alb})\" class=\"song-link\">{nom_alb_escape}</a>"
            
            # Franchissement d'un cap de 100M (Album)
            if (s_act // 100_000_000) > (s_vei // 100_000_000):
                val = int(s_act // 100_000_000) * 100
                m_text = f"{val/1000:.1f} Billion" if val >= 1000 else f"{val} Million"
                news_items.append({
                    "date": date_disp, "type": "album_milestone", "icon": "💽",
                    "text": f"The album {link_alb} surpassed <b>{m_text}</b> streams!"
                })
            
            # Peak Quotidien (Highest since...) pour les Albums
            if d_act > 500_000:
                a_past = df_a[df_a.index < d_actuel]['Daily_num']
                if not a_past.empty:
                    higher_past = a_past[a_past >= d_act]
                    if higher_past.empty:
                        news_items.append({
                            "date": date_disp, "type": "album_peak", "icon": "🚀",
                            "text": f"The album {link_alb} reached a new tracking peak of <b>{format_en(d_act)}</b> daily streams!"
                        })
                    else:
                        last_higher_date = higher_past.index.max()
                        days_since = (curr_date_obj - datetime.strptime(last_higher_date, "%Y-%m-%d")).days
                        if days_since >= 25:
                            last_d = datetime.strptime(last_higher_date, '%Y-%m-%d').strftime('%b %d, %Y')
                            news_items.append({
                                "date": date_disp, "type": "album_peak", "icon": "📈",
                                "text": f"The album {link_alb} reached <b>{format_en(d_act)}</b> daily streams, its highest since {last_d}!"
                            })

    # ⚔️ DÉTECTION DES DÉPASSEMENTS (Overtakes)
    dict_act = dict(zip(df_actuel['Unique_ID'], df_actuel['Streams_num']))
    dict_vei = dict(zip(df_veille['Unique_ID'], df_veille['Streams_num']))
    uids_to_check = df_actuel.sort_values('Streams_num', ascending=False).head(100)['Unique_ID'].tolist()
    
    overtakes_today = []
    for uid_a in uids_to_check:
        for uid_b in uids_to_check:
            if uid_a == uid_b: continue
            s_a_act, s_b_act = dict_act.get(uid_a, 0), dict_act.get(uid_b, 0)
            s_a_vei, s_b_vei = dict_vei.get(uid_a, 0), dict_vei.get(uid_b, 0)
            
            if s_a_vei > 0 and s_b_vei > 0 and s_a_act > s_b_act and s_a_vei < s_b_vei:
                titre_a = html.escape(df_actuel[df_actuel['Unique_ID'] == uid_a]['Song Title'].values[0])
                titre_b = html.escape(df_actuel[df_actuel['Unique_ID'] == uid_b]['Song Title'].values[0])
                uid_a_safe = uid_a.replace("'", "\\'").replace('"', '&quot;')
                uid_b_safe = uid_b.replace("'", "\\'").replace('"', '&quot;')
                link_a = f"<a href=\"javascript:void(0)\" onclick=\"afficherDetailsChanson('{uid_a_safe}')\" class=\"song-link\">{titre_a}</a>"
                link_b = f"<a href=\"javascript:void(0)\" onclick=\"afficherDetailsChanson('{uid_b_safe}')\" class=\"song-link\">{titre_b}</a>"
                overtakes_today.append(f"{link_a} just overtook {link_b} in total streams!")
    
    for ot in overtakes_today[:5]:
        news_items.append({"date": date_disp, "type": "overtake", "icon": "⚔️", "text": ot})

    # 🎵 ANALYSE DES CHANSONS (Caps et Highest Since...)
    for uid in df_actuel['Unique_ID']:
        s_act = dict_act.get(uid, 0)
        d_act = pivot_daily.loc[d_actuel, uid] if uid in pivot_daily.columns else 0
        titre = html.escape(df_actuel[df_actuel['Unique_ID'] == uid]['Song Title'].values[0])
        uid_safe = uid.replace("'", "\\'").replace('"', '&quot;')
        link_titre = f"<a href=\"javascript:void(0)\" onclick=\"afficherDetailsChanson('{uid_safe}')\" class=\"song-link\">{titre}</a>"
        
        cover_url = track_to_cover_news.get(uid, default_img)
        
        # Franchissement d'un cap de 100M
        s_vei = dict_vei.get(uid, 0)
        if s_vei > 0:
            if (s_act // 100_000_000) > (s_vei // 100_000_000):
                val = int(s_act // 100_000_000) * 100
                m_text = f"{val/1000:.1f} Billion" if val >= 1000 else f"{val} Million"
                news_items.append({
                    "date": date_disp, "type": "milestone", "icon": "💿",
                    "text": f"{link_titre} surpassed <b>{m_text}</b> streams!"
                })
        
        # Peak Local Quotidien (Highest since...) pour les Chansons
        if d_act > 100_000:
            s_past = pivot_daily[uid].loc[pivot_daily.index < d_actuel]
            if not s_past.empty:
                higher_past = s_past[s_past >= d_act]
                if higher_past.empty:
                    news_items.append({
                        "date": date_disp, "type": "peak", "icon": "🚀",
                        "text": f"{link_titre} reached a new tracking peak of <b>{format_en(d_act)}</b> daily streams!"
                    })
                else:
                    last_higher_date = higher_past.index.max()
                    days_since = (curr_date_obj - datetime.strptime(last_higher_date, "%Y-%m-%d")).days
                    if days_since >= 25: 
                        last_d = datetime.strptime(last_higher_date, '%Y-%m-%d').strftime('%b %d, %Y')
                        news_items.append({
                            "date": date_disp, "type": "peak", "icon": "📈",
                            "text": f"{link_titre} reached <b>{format_en(d_act)}</b> daily streams, its highest since {last_d}!"
                        })

# 3. Tri chronologique et Regroupement par Date
news_items = sorted(news_items, key=lambda x: datetime.strptime(x['date'], "%b %d, %Y"), reverse=True)

grouped_news = {}
for item in news_items:
    d = item['date']
    if d not in grouped_news: grouped_news[d] = []
    grouped_news[d].append(item)

# 4. Génération du code HTML
html_news_feed = "<div class='timeline-container'>"
if not grouped_news:
    html_news_feed += "<p style='text-align:center; color:#666; font-style:italic;'>No recent milestones or peaks in the past 15 days. Keep streaming!</p>"
else:
    for date_disp, items in grouped_news.items():
        html_news_feed += f"<div class='timeline-item'>"
        html_news_feed += f"<div class='timeline-dot'></div>"
        html_news_feed += f"<span class='timeline-date'>{date_disp}</span>"
        html_news_feed += "<div class='timeline-events'>"
        
        for item in items:
            badge_class = "badge-global"
            badge_text = "Global Stat"
            if item['type'] == "milestone":
                badge_class = "badge-milestone"
                badge_text = "Song Milestone"
            elif item['type'] == "album_milestone":
                badge_class = "badge-milestone"
                badge_text = "Album Milestone"
            elif item['type'] == "peak":
                badge_class = "badge-peak"
                badge_text = "Song Peak"
            elif item['type'] == "album_peak":
                badge_class = "badge-peak"
                badge_text = "Album Peak"
            elif item['type'] == "global_peak":
                badge_class = "badge-global"
                badge_text = "Global Peak"
            elif item['type'] == "listeners":
                badge_class = "badge-listeners"
                badge_text = "Audience"
            elif item['type'] == "overtake":
                badge_class = "badge-overtake"
                badge_text = "Overtake"
            elif item['type'] == "rank_up":
                badge_class = "badge-listeners"
                badge_text = "Rank Up"
                
            html_news_feed += f"""
            <div class='timeline-card'>
                <div class='timeline-icon {badge_class}'>{item['icon']}</div>
                <div class='timeline-content'>
                    <div class='timeline-badge {badge_class}'>{badge_text}</div>
                    <div class='timeline-text'>{item['text']}</div>
                </div>
            </div>
            """
        html_news_feed += "</div></div>"
html_news_feed += "</div>"


# ==========================================
# 6. CRÉATION DU FICHIER HTML
# ==========================================
html_content = f"""
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dashboard Ariana Grande</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; padding: 0; background-color: #f4f7f6; color: #333; }}
        .header {{ background-color: #257059; color: white; text-align: center; padding: 50px 20px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
        .header h1 {{ margin: 0; font-size: 2.5em; }}
        .header p {{ margin-top: 10px; font-size: 1.1em; opacity: 0.9; }}
        .container {{ max-width: 1200px; margin: -30px auto 40px auto; padding: 0 20px; }}
        .card {{ background-color: white; border-radius: 15px; padding: 30px; box-shadow: 0 10px 20px rgba(0,0,0,0.05); width: 100%; box-sizing: border-box; }}
        
        .song-link {{ color: #257059; font-weight: bold; text-decoration: none; transition: color 0.2s; }}
        .song-link:hover {{ text-decoration: underline; color: #174738; cursor: pointer; }}
        
        .tab {{ overflow: hidden; border-bottom: 2px solid #eaeaea; margin-bottom: 20px; display: flex; justify-content: center; flex-wrap: wrap; }}
        .tab button {{ background-color: inherit; float: left; border: none; outline: none; cursor: pointer; padding: 14px 24px; transition: 0.3s; font-size: 17px; color: #555; font-weight: bold; border-radius: 10px 10px 0 0; }}
        .tab button:hover {{ background-color: #f1f1f1; }}
        .tab button.active {{ background-color: #257059; color: white; }}
        .tabcontent {{ display: none; animation: fadeEffect 0.5s; }}
        
        .subtab {{ display: flex; justify-content: center; gap: 10px; margin-bottom: 20px; flex-wrap: wrap; }}
        .subtab button {{ background-color: #e2e8e5; border: none; border-radius: 20px; padding: 8px 20px; font-weight: bold; color: #333; cursor: pointer; transition: 0.3s; }}
        .subtab button:hover {{ background-color: #cdd9d4; }}
        .subtab button.active {{ background-color: #257059; color: white; }}
        
        .table-chansons {{ width: 100%; border-collapse: collapse; }}
        .table-chansons th {{ background-color: #f8f9fa; color: #555; padding: 15px; text-align: right; border-bottom: 2px solid #eaeaea; }}
        .table-chansons td {{ padding: 12px 15px; text-align: right; border-bottom: 1px solid #eaeaea; }}
        .table-chansons th:first-child, .table-chansons td:first-child {{ text-align: left; }}
        .table-listeners th:nth-child(2), .table-listeners td:nth-child(2) {{ text-align: left; }}
        .table-chansons tr:hover {{ background-color: #f1f1f1; }}
        
        .auto-index tbody {{ counter-reset: row-num; }}
        .auto-index tbody tr {{ counter-increment: row-num; }}
        .auto-index tbody tr td:first-child::before {{ content: counter(row-num) "."; color: #999; font-weight: bold; display: inline-block; width: 25px; margin-right: 8px; text-align: right; }}
        .auto-index th:first-child {{ padding-left: 48px; }}
        
        .sortable th {{ cursor: pointer; position: relative; padding-right: 20px; }}
        .sortable th:hover {{ background-color: #e2e8e5; }}
        .sortable th::after {{ content: '↕'; position: absolute; right: 5px; color: #bbb; }}
        .sortable th.asc::after {{ content: '↑'; color: #257059; font-weight: bold; }}
        .sortable th.desc::after {{ content: '↓'; color: #257059; font-weight: bold; }}
        
        .info-prediction {{ background-color: #e8f4f0; color: #257059; padding: 15px; border-radius: 8px; text-align: center; margin-bottom: 20px; font-weight: bold; }}
        .chart-container {{ position: relative; height: 400px; width: 100%; margin-bottom: 50px; padding: 20px; box-sizing: border-box; }}
        .donut-container {{ position: relative; height: 450px; width: 100%; margin: 20px auto; }}
        
        .btn-retour {{ background-color: #333; color: white; padding: 10px 20px; border: none; border-radius: 8px; cursor: pointer; font-size: 16px; font-weight: bold; margin-bottom: 20px; transition: 0.3s; }}
        .btn-retour:hover {{ background-color: #555; }}

        .big-listener-btn {{ background-color: #ffffff; border: 2px solid #eaeaea; border-radius: 15px; padding: 20px; margin-top: 15px; }}
        .listeners-clickable {{ transition: all 0.3s ease; cursor: pointer; }}
        .listeners-clickable:hover {{ transform: translateY(-3px); box-shadow: 0 8px 15px rgba(37,112,89,0.15); border-color: #257059; }}
        .listeners-static {{ cursor: default; }}
        
        .stat-card {{ background-color: #f8f9fa; border: 2px solid #eaeaea; border-radius: 12px; padding: 20px; text-align: center; flex: 1; min-width: 150px; }}
        .stat-card h4 {{ margin: 0; color: #555; font-size: 1.1em; }}
        .stat-card p {{ margin: 10px 0 0 0; color: #257059; font-size: 1.8em; font-weight: bold; }}

        .tracker-container {{ display: flex; flex-direction: column; align-items: center; width: 100%; margin-top: 10px; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }}
        .tracker-row {{ display: flex; align-items: stretch; width: 100%; gap: 15px; margin-bottom: 5px; }}
        .tracker-label {{ background-color: #f0f3f1; color: #257059; font-weight: bold; padding: 12px 15px; border: 1px dashed #b0c4b1; transform: skew(-3deg); flex: 0 0 140px; text-align: center; font-size: 1.1em; display: flex; flex-direction: row; align-items: center; justify-content: center; gap: 4px; box-shadow: 1px 1px 3px rgba(0,0,0,0.05); white-space: nowrap; }}
        .tracker-value {{ background-color: #222; color: #fff; font-weight: bold; font-size: 1.3em; padding: 12px 20px; flex: 1; text-align: right; letter-spacing: 1px; border-radius: 3px; display: flex; align-items: center; justify-content: flex-end; font-family: 'Courier New', Courier, monospace; }}
        
        .tracker-total-container {{ display: flex; align-items: center; width: 100%; max-width: 550px; gap: 20px; margin-top: 20px; padding-top: 20px; }}
        .tracker-total-label {{ background-color: #257059; color: #fff; font-weight: bold; font-size: 2em; padding: 10px 20px; transform: skew(-3deg); box-shadow: 2px 2px 0px rgba(0,0,0,0.2); }}
        .tracker-total-value {{ background-color: #f4f7f6; color: #222; font-weight: 900; font-size: 2.8em; padding: 15px 30px; flex: 1; text-align: center; border: 2px solid #257059; box-shadow: 4px 4px 0px rgba(37,112,89,0.3); font-family: 'Segoe UI', sans-serif; letter-spacing: 1px; display: flex; flex-direction: column; justify-content: center; }}
        .total-since {{ font-size: 0.3em; color: #666; font-weight: normal; margin-top: 5px; letter-spacing: 0; align-self: flex-end; }}

        .top10-container {{ display: flex; gap: 20px; justify-content: center; flex-wrap: wrap; width: 100%; margin: 0 auto; }}
        .top10-card {{ flex: 1; min-width: 320px; background-color: #ffffff; border: 2px solid #eaeaea; border-radius: 12px; padding: 25px; box-shadow: 0 8px 15px rgba(0,0,0,0.03); }}
        .top10-title {{ color: #257059; text-align: center; margin-top: 0; margin-bottom: 20px; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; font-size: 1.4em; }}
        .top10-item {{ display: flex; align-items: center; justify-content: space-between; padding: 12px 0; border-bottom: 1px solid #f0f0f0; }}
        .top10-item:last-child {{ border-bottom: none; }}
        .top10-rank {{ font-weight: 900; color: #999; width: 30px; font-size: 1.1em; }}
        .top10-song {{ flex: 1; font-weight: bold; color: #333; margin-right: 15px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
        .top10-streams {{ font-family: 'Courier New', Courier, monospace; font-weight: bold; color: #257059; font-size: 1.1em; background-color: #f4f7f6; padding: 4px 8px; border-radius: 4px; }}

        /* DESIGN SPOTIFY CHARTS CLONE (Pleine largeur) */
        .sc-container {{ font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; color: #121212; background: white; }}
        .sc-cards-grid {{ display: flex; flex-direction: column; gap: 25px; margin-top: 20px; width: 100%; }}
        .sc-ariana-card {{ background-color: white; border: 2px solid #257059; border-radius: 12px; padding: 25px; width: 100%; box-sizing: border-box; box-shadow: 4px 4px 0px rgba(37,112,89,0.2); transition: transform 0.2s; }}
        .sc-ariana-card:hover {{ transform: translateY(-3px); box-shadow: 6px 6px 0px rgba(37,112,89,0.2); }}
        
        .sc-card-main {{ display: flex; gap: 30px; align-items: stretch; }}
        .sc-ariana-img-large {{ width: 230px; height: 230px; border-radius: 12px; object-fit: cover; box-shadow: 0 4px 10px rgba(0,0,0,0.15); background-color: #eaeaea; flex-shrink: 0; }}
        .sc-card-info {{ display: flex; flex-direction: column; justify-content: space-between; flex: 1; min-width: 0; padding: 5px 0; }}
        .sc-ariana-rank {{ font-size: 1.8em; font-weight: 900; color: #222; display: flex; align-items: center; margin-bottom: 5px; }}
        .sc-ariana-track {{ font-size: 1.6em; font-weight: bold; color: #257059; margin: 0 0 5px 0; line-height: 1.2; }}
        .sc-ariana-streams {{ font-family: 'Courier New', monospace; font-weight: bold; color: #666; font-size: 1.2em; margin-bottom: 15px; }}
        
        /* Boîte grise avec stats réparties à équidistance */
        .sc-ariana-stats {{ display: flex; justify-content: space-between; gap: 10px; background-color: #f4f7f6; padding: 15px 25px; border-radius: 8px; border: 1px dashed #b0c4b1; margin-bottom: 15px; flex-wrap: wrap; }}
        
        .sc-astat {{ display: flex; flex-direction: column; align-items: center; flex: 1; text-align: center; }}
        .sc-alab {{ font-size: 0.85em; text-transform: uppercase; color: #888; font-weight: bold; margin-bottom: 5px; letter-spacing: 1px; }}
        .sc-aval {{ font-size: 1.4em; font-weight: 900; color: #222; }}
        
        .sc-trend {{ font-size: 0.45em; padding: 4px 8px; border-radius: 4px; margin-left: 10px; vertical-align: middle; }}
        .sc-up {{ background-color: #e8f5e9; color: #2e7d32; }}
        .sc-down {{ background-color: #ffebee; color: #c62828; }}
        .sc-neutral {{ background-color: #f5f5f5; color: #757575; }}
        .sc-new {{ background-color: #e3f2fd; color: #1565c0; }}
        
        .sc-toggle {{ font-weight: bold; font-size: 1em; color: #555; cursor: pointer; text-align: right; margin-top: 10px; align-self: flex-end; }}
        .sc-toggle:hover {{ text-decoration: underline; color: #257059; }}
        
        .sc-details {{ display: none; padding: 25px; border-top: 1px dashed #eaeaea; background-color: #fafafa; font-size: 1em; margin-top: 20px; border-radius: 8px; }}
        .sc-grid {{ display: grid; grid-template-columns: 200px 1fr; gap: 12px; }}
        .sc-grid strong {{ color: #555; }}

        /* 💡 DESIGN DU GRAPHIQUE BARRES ALBUMS (IMAGE) CORRIGÉ */
        .album-visual-chart {{ display: flex; justify-content: center; align-items: flex-end; gap: 15px; margin: 20px auto 40px auto; padding: 20px 20px 10px 20px; background-color: #f4f7f6; border-radius: 12px; max-width: 900px; }}
        .avc-bar-container {{ display: flex; flex-direction: column; align-items: center; justify-content: flex-end; flex: 1; max-width: 100px; cursor: pointer; transition: transform 0.2s; }}
        .avc-bar-container:hover {{ transform: translateY(-5px); }}
        .avc-streams {{ font-weight: 900; color: #222; margin-bottom: 8px; font-size: 1.1em; font-family: 'Segoe UI', Tahoma, sans-serif; }}
        .avc-bar {{ width: 100%; background-size: cover; background-position: center; border-radius: 4px; box-shadow: 0 4px 8px rgba(0,0,0,0.2); transition: box-shadow 0.2s; }}
        .avc-bar-container:hover .avc-bar {{ box-shadow: 0 8px 15px rgba(37,112,89,0.4); }}
        .avc-label {{ margin-top: 10px; font-size: 0.75em; text-align: center; color: #555; font-weight: bold; height: 35px; display: flex; align-items: flex-start; justify-content: center; line-height: 1.2; }}
        
        /* 💡 DESIGN : VINYL PLAQUES (BILLION CLUB) */
        .plaque-grid {{ display: flex; gap: 30px; justify-content: center; flex-wrap: wrap; margin-bottom: 40px; }}
        .plaque-card {{ background: #111; padding: 20px; border-radius: 8px; width: 220px; border: 2px solid #444; text-align: center; box-shadow: 0 15px 30px rgba(0,0,0,0.5); position: relative; overflow: hidden; transition: transform 0.3s; cursor: pointer; }}
        .plaque-card:hover {{ transform: translateY(-10px); }}
        .plaque-title {{ font-size: 0.9em; text-transform: uppercase; letter-spacing: 2px; margin-bottom: 20px; font-weight: bold; }}
        /* Le vinyle : l'image prend toute la place, et on ajoute une ombre interne */
        .vinyl {{ width: 140px; height: 140px; border-radius: 50%; margin: 0 auto 20px auto; border: 4px solid #333; position: relative; box-shadow: 0 0 15px rgba(0,0,0,0.8); background-size: cover; background-position: center; animation: spin 4s linear infinite; }}
        /* Le vrai trou au centre */
        .vinyl-hole {{ position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); width: 16px; height: 16px; border-radius: 50%; background: #111; border: 2px solid #222; z-index: 2; box-shadow: inset 0 2px 5px rgba(0,0,0,0.8); }}
        @keyframes spin {{ 100% {{ transform: rotate(360deg); }} }}
        .plaque-song {{ color: white; font-weight: bold; font-size: 1.1em; margin-bottom: 5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
        .plaque-streams {{ color: #888; font-family: 'Courier New', Courier, monospace; font-size: 0.95em; }}

        /* 💡 DESIGN : NEWS FEED (TIMELINE GROUPÉE) */
        .timeline-container {{ position: relative; max-width: 700px; margin: 0 auto; padding-left: 30px; font-family: 'Segoe UI', sans-serif; }}
        .timeline-container::before {{ content: ''; position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: #e2e8e5; border-radius: 2px; }}
        
        .timeline-item {{ position: relative; margin-bottom: 30px; }}
        .timeline-dot {{ position: absolute; left: -39px; top: 5px; width: 14px; height: 14px; border-radius: 50%; background: #257059; border: 4px solid #f4f7f6; box-shadow: 0 0 0 1px #b0c4b1; transition: transform 0.2s; }}
        .timeline-item:hover .timeline-dot {{ transform: scale(1.3); background: #d4af37; }}
        
        .timeline-date {{ font-size: 0.9em; font-weight: 900; color: #888; margin-bottom: 12px; text-transform: uppercase; letter-spacing: 1.5px; display: block; }}
        
        .timeline-events {{ display: flex; flex-direction: column; gap: 12px; }}
        .timeline-card {{ background: white; border-radius: 12px; padding: 15px 20px; display: flex; gap: 15px; align-items: center; box-shadow: 0 4px 15px rgba(0,0,0,0.03); border: 1px solid #eaeaea; transition: transform 0.2s, box-shadow 0.2s; }}
        .timeline-card:hover {{ transform: translateX(5px); box-shadow: 0 6px 20px rgba(37,112,89,0.1); border-color: #b0c4b1; }}
        
        /* 💡 NOUVEAU : Les icônes à la place des images */
        .timeline-icon {{ width: 45px; height: 45px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 1.4em; flex-shrink: 0; }}
        
        .timeline-content {{ flex: 1; font-size: 1.1em; color: #222; line-height: 1.4; }}
        .timeline-text {{ margin-top: 5px; }}
        
        .timeline-badge {{ display: inline-block; padding: 4px 10px; border-radius: 12px; font-size: 0.65em; font-weight: 900; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 2px; }}
        
        /* Les couleurs des badges et des icônes ! */
        .badge-milestone {{ background: #fff3cd; color: #856404; border: 1px solid #ffeeba; }}
        .badge-peak {{ background: #e8f4f0; color: #257059; border: 1px solid #b0c4b1; }}
        .badge-global {{ background: #e2e3e5; color: #383d41; border: 1px solid #d6d8db; }}
        .badge-listeners {{ background: #e3f2fd; color: #1565c0; border: 1px solid #b6d4fe; }}
        .badge-overtake {{ background: #fde8e8; color: #c62828; border: 1px solid #f5c6cb; }}
        /* 💡 NOUVEAU : Le bouton select invisible */
        .invisible-select {{ appearance: none; -webkit-appearance: none; -moz-appearance: none; border: none; background: transparent; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; font-size: 1em; font-weight: 900; color: #888; cursor: pointer; padding: 0 5px; outline: none; text-align: right; text-decoration: underline; text-decoration-style: dotted; text-underline-offset: 4px; transition: color 0.2s; }}
        .invisible-select:hover {{ color: #257059; }}
    </style>
</head>
<body>

    <div class="header">
        <h1>🎵 Spotify Stats</h1>
        <p>Ariana Grande - Data from {date_jour}</p>
    </div>

    <div class="container">
        
        <div class="card" id="DashboardPrincipal">
            
            <div class="tab">
              <button class="tablinks" onclick="openTab(event, 'Artiste')" id="defaultOpen">👩‍🎤 Artist</button>
              <button class="tablinks" onclick="openTab(event, 'Listeners')">🌍 Listeners</button>
              <button class="tablinks" onclick="openTab(event, 'Albums')">💿 Albums</button>
              <button class="tablinks" onclick="openTab(event, 'Songs')">📊 Songs</button>
              <button class="tablinks" onclick="openTab(event, 'SpotifyCharts')">🌐 Spotify Charts</button>
            </div>

            <!-- ONGLET ARTISTE -->
            <div id="Artiste" class="tabcontent">
                <div class="subtab">
                    <button class="subtab-artist active" onclick="openSubTab(event, 'Artist-Overview', 'subtab-artist')" id="defaultArtist">Overview</button>
                    <button class="subtab-artist" onclick="openSubTab(event, 'Artist-Charts', 'subtab-artist')">📉 Charts</button>
                    <button class="subtab-artist" onclick="openSubTab(event, 'Artist-Periodic', 'subtab-artist')">📅 Monthly/Yearly Streams</button>
                    <button class="subtab-artist" onclick="openSubTab(event, 'Artist-News', 'subtab-artist')">🔔 Latest News</button>
                </div>
                
                <div id="Artist-Overview" class="subtab-artist-content" style="display:block;">
                    <h2 style="color: #257059; margin-top: 0;">Streams Overview</h2>
                    <div style="overflow-x: auto;">{html_tableau_resume}</div>
                    <hr style="border: 1px solid #eaeaea; margin: 40px 0;">
                    <h2 style="color: #257059;">🍩 Daily Market Share</h2>
                    <p style="color: #666; margin-top: -10px;">Top 10 songs generating the most streams today</p>
                    <div class="donut-container"><canvas id="chartMarketShare"></canvas></div>
                </div>
                
                <div id="Artist-Charts" class="subtab-artist-content" style="display:none;">
                    <h2 style="text-align:center; color:#257059;">Global Cumulated Streams</h2>
                    <div class="chart-container"><canvas id="chartTotalGlobal"></canvas></div>
                    <div class="chart-container"><canvas id="chartDailyGlobal"></canvas></div>
                    <hr style="border: 1px solid #eaeaea; margin: 40px 0;">
                    <h2 style="text-align:center; color:#257059;">⚔️ Song Comparator</h2>
                    <div style="display:flex; justify-content:center; gap: 20px; margin-bottom: 20px;">
                        <select id="songSelect1" onchange="updateComparator()" style="padding: 10px; border-radius: 8px; font-size: 16px; border: 2px solid #257059; max-width: 300px;"></select>
                        <span style="font-size: 20px; align-self: center; font-weight: bold; color: #555;">VS</span>
                        <select id="songSelect2" onchange="updateComparator()" style="padding: 10px; border-radius: 8px; font-size: 16px; border: 2px solid #257059; max-width: 300px;"></select>
                    </div>
                    <div class="chart-container"><canvas id="chartComparator"></canvas></div>
                </div>

                <div id="Artist-Periodic" class="subtab-artist-content" style="display:none;">
                    {html_periodic}
                    <hr style="border: 1px solid #eaeaea; margin: 10px 0 40px 0;">
                    <h2 style="color: #257059; text-align: center; margin-bottom: 30px;">🔥 Top Gaining Songs</h2>
                    {html_top10_container}
                </div>

                <div id="Artist-News" class="subtab-artist-content" style="display:none;">
                    <h2 style="color: #257059; text-align: center; margin-top: 0; margin-bottom: 30px;">🔔 Recent Achievements</h2>
                    {html_news_feed}
                </div>
            </div>

            <!-- ONGLET LISTENERS -->
            <div id="Listeners" class="tabcontent">
                <div class="subtab">
                    <button class="subtab-list active" onclick="openSubTab(event, 'List-Overview', 'subtab-list')" id="defaultList">Overview</button>
                    <button class="subtab-list" onclick="openSubTab(event, 'List-Evo', 'subtab-list')">Evolution Chart</button>
                    <button class="subtab-list" onclick="openSubTab(event, 'List-Rank', 'subtab-list')">Global Ranking</button>
                </div>
                <div id="List-Overview" class="subtab-list-content" style="display:block;">
                    <h2 style="color: #257059;">Monthly Listeners Overview</h2>
                    <div class="big-listener-btn listeners-static">{html_listeners_grid}</div>
                </div>
                <div id="List-Evo" class="subtab-list-content" style="display:none;">
                    <div class="chart-container"><canvas id="chartListenersGlobal"></canvas></div>
                </div>
                <div id="List-Rank" class="subtab-list-content" style="display:none;">
                    <div style="overflow-x: auto;">{html_tableau_classement}</div>
                </div>
            </div>

            <!-- ONGLET ALBUMS -->
            <div id="Albums" class="tabcontent">
                <div class="subtab">
                    <button class="subtab-albums active" onclick="openSubTab(event, 'Albums-Overview', 'subtab-albums')" id="defaultAlbums">Overview</button>
                    <button class="subtab-albums" onclick="openSubTab(event, 'Albums-Predictions', 'subtab-albums')">🔮 Predictions</button>
                </div>
                
                <div id="Albums-Overview" class="subtab-albums-content" style="display:block;">
                    {html_visual_chart} <!-- 💡 LE NOUVEAU GRAPHIQUE À BARRES ! -->
                    <hr style="border: 1px dashed #eaeaea; margin: 30px 0;">
                    <p style="color: #666; font-style: italic; text-align: center; margin-bottom: 20px;">Click on an album to see its tracklist and evolution.</p>
                    {html_tableau_albums_list}
                </div>
                <div id="Albums-Predictions" class="subtab-albums-content" style="display:none;">
                    <div class="info-prediction">Projection based on {jours_restants} remaining days in the year.</div>
                    {html_tableau_albums_pred_list}
                </div>
            </div>

            <!-- ONGLET SONGS -->
            <div id="Songs" class="tabcontent">
                <div class="subtab">
                    <button class="subtab-songs active" onclick="openSubTab(event, 'Songs-Overview', 'subtab-songs')" id="defaultSongs">Overview</button>
                    <button class="subtab-songs" onclick="openSubTab(event, 'Songs-Billion', 'subtab-songs')">💿 Billion Club</button>
                    <button class="subtab-songs" onclick="openSubTab(event, 'Songs-Evolution', 'subtab-songs')">📈 Evolution</button>
                    <button class="subtab-songs" onclick="openSubTab(event, 'Songs-Predictions', 'subtab-songs')">🔮 Predictions</button>
                    <button class="subtab-songs" onclick="openSubTab(event, 'Songs-Targets', 'subtab-songs')">🎯 Next 100M Targets</button>
                    <button class="subtab-songs" onclick="openSubTab(event, 'Songs-Overtakes', 'subtab-songs')">🏎️ Time to Overtake</button>
                </div>
                
                <div id="Songs-Overview" class="subtab-songs-content" style="display:block;">
                    {html_tableau_global}
                </div>
                <div id="Songs-Evolution" class="subtab-songs-content" style="display:none;">
                    {html_tableau_evo}
                </div>
                <div id="Songs-Predictions" class="subtab-songs-content" style="display:none;">
                    <div class="info-prediction">Projection based on {jours_restants} remaining days in the year.</div>
                    {html_tableau_pred}
                </div>
                <div id="Songs-Targets" class="subtab-songs-content" style="display:none;">
                    <div class="info-prediction">Estimated days to reach the next 100M threshold based on current Daily Streams.</div>
                    {html_tableau_ms}
                </div>
                <div id="Songs-Overtakes" class="subtab-songs-content" style="display:none;">
                    <div class="info-prediction">Songs catching up to others in Total Streams!</div>
                    {html_tableau_overtake}
                </div>
                <div id="Songs-Billion" class="subtab-songs-content" style="display:none;">
                    <h2 style="color: #257059; text-align: center; margin-top: 0; margin-bottom: 30px;">💿 The Billionaires Club ({total_billionaires})</h2>
                    {html_billion_club}
                </div>
            </div>

            <!-- ONGLET SPOTIFY CHARTS -->
            <div id="SpotifyCharts" class="tabcontent">
                <div class="subtab">
                    <button class="subtab-sc active" onclick="openSubTab(event, 'SC-DailySongs', 'subtab-sc')" id="defaultSC">Daily Top Songs</button>
                    <button class="subtab-sc" onclick="openSubTab(event, 'SC-Artists', 'subtab-sc')">Top Artists Ranking</button>
                    <button class="subtab-sc" onclick="openSubTab(event, 'SC-WeeklySongs', 'subtab-sc')">Weekly Top Songs</button>
                    <button class="subtab-sc" onclick="openSubTab(event, 'SC-WeeklyAlbums', 'subtab-sc')">Weekly Top Albums</button>
                </div>
                
                <div id="SC-DailySongs" class="subtab-sc-content" style="display:block;">
                    <h2 style="color: #257059; text-align: center; margin-top: 0; margin-bottom: 30px;">🌐 Spotify Daily Top Songs (Global)</h2>
                    {html_spotify_daily_songs}
                </div>
                <div id="SC-WeeklySongs" class="subtab-sc-content" style="display:none;">
                    <h2 style="color: #257059; text-align: center; margin-top: 0; margin-bottom: 30px;">🌐 Spotify Weekly Top Songs (Global)</h2>
                    {html_spotify_weekly_songs}
                </div>
                <div id="SC-WeeklyAlbums" class="subtab-sc-content" style="display:none;">
                    <h2 style="color: #257059; text-align: center; margin-top: 0; margin-bottom: 30px;">🌐 Spotify Weekly Top Albums (Global)</h2>
                    {html_spotify_weekly_albums}
                </div>
                <div id="SC-Artists" class="subtab-sc-content" style="display:none;">
                    <h2 style="color: #257059; text-align: center; margin-top: 0; margin-bottom: 30px;">🌐 Spotify Top Artists (Global)</h2>
                    {html_spotify_artists}
                </div>
            </div>

        </div>

        <!-- ZONE DÉTAIL CHANSON -->
        <div class="card" id="PageDetailChanson" style="display: none;">
            <button class="btn-retour" onclick="retourDeChanson()">⬅ Back</button>
            <h2 id="TitreChansonDetail" style="text-align: center; color: #257059; font-size: 2em; margin-top: 0;">Titre</h2>
            <div class="chart-container" style="height: 350px;"><canvas id="chartChansonTotal"></canvas></div>
            <div class="subtab" style="margin-top: 30px;">
                <button class="subtab-song active" onclick="openSubTab(event, 'Song-Daily-Brut', 'subtab-song')" id="defaultSong">Daily Streams</button>
                <button class="subtab-song" onclick="openSubTab(event, 'Song-Daily-Lisse', 'subtab-song')">🌊 7-Day Rolling Average</button>
            </div>
            <div id="Song-Daily-Brut" class="subtab-song-content" style="display:block;"><div class="chart-container" style="height: 350px;"><canvas id="chartChansonDaily"></canvas></div></div>
            <div id="Song-Daily-Lisse" class="subtab-song-content" style="display:none;"><div class="chart-container" style="height: 350px;"><canvas id="chartChansonDaily7d"></canvas></div></div>
        </div>

        <!-- ZONE DÉTAIL ALBUM -->
        <div class="card" id="PageDetailAlbum" style="display: none;">
            <button class="btn-retour" onclick="fermerPopups()">⬅ Back to Dashboard</button>
            <h2 id="TitreAlbumDetail" style="text-align: center; color: #257059; font-size: 2em; margin-top: 0;">Album</h2>
            <div class="chart-container" style="height: 350px;"><canvas id="chartAlbumTotal"></canvas></div>
            <div class="chart-container" style="height: 350px;"><canvas id="chartAlbumDaily"></canvas></div>
            
            <div class="subtab" style="margin-top: 40px;">
                <button class="subtab-album-detail active" onclick="openSubTab(event, 'Album-Tracklist-Perf', 'subtab-album-detail')" id="btnAlbumPerf">💿 Tracklist Performance</button>
                <button class="subtab-album-detail" onclick="openSubTab(event, 'Album-Tracklist-Pred', 'subtab-album-detail')" id="btnAlbumPred">🔮 Tracklist Predictions</button>
            </div>
            
            <div id="Album-Tracklist-Perf" class="subtab-album-detail-content" style="display:block;">
                <div id="album-tracklists-container">{html_album_tracklists}</div>
            </div>
            <div id="Album-Tracklist-Pred" class="subtab-album-detail-content" style="display:none;">
                <div id="album-tracklists-pred-container">{html_album_pred_tracklists}</div>
            </div>
        </div>

    </div>

    <script>
    function openTab(evt, tabName) {{
      var i, tabcontent, tablinks;
      tabcontent = document.getElementsByClassName("tabcontent");
      for (i = 0; i < tabcontent.length; i++) {{ tabcontent[i].style.display = "none"; }}
      tablinks = document.getElementsByClassName("tablinks");
      for (i = 0; i < tablinks.length; i++) {{ tablinks[i].className = tablinks[i].className.replace(" active", ""); }}
      document.getElementById(tabName).style.display = "block";
      if(evt) evt.currentTarget.className += " active";
      
      if(tabName === 'Artiste' && document.getElementById('defaultArtist')) document.getElementById('defaultArtist').click();
      if(tabName === 'Listeners' && document.getElementById('defaultList')) document.getElementById('defaultList').click();
      if(tabName === 'Songs' && document.getElementById('defaultSongs')) document.getElementById('defaultSongs').click();
      if(tabName === 'SpotifyCharts' && document.getElementById('defaultSC')) document.getElementById('defaultSC').click();
      if(tabName === 'Albums' && document.getElementById('defaultAlbums')) document.getElementById('defaultAlbums').click();
      
      window.dispatchEvent(new Event('resize')); 
    }}
    document.getElementById("defaultOpen").click();

    function allerVersListeners() {{
        let tabs = document.getElementsByClassName("tablinks");
        for (let i = 0; i < tabs.length; i++) {{
            if (tabs[i].innerText.includes("Listeners")) {{ tabs[i].click(); break; }}
        }}
        document.getElementById("defaultList").click();
        window.scrollTo(0, 0);
    }}

    function openSubTab(evt, tabName, groupClass) {{
      var i, tabcontent, tablinks;
      tabcontent = document.getElementsByClassName(groupClass + "-content");
      for (i = 0; i < tabcontent.length; i++) {{ tabcontent[i].style.display = "none"; }}
      tablinks = document.getElementsByClassName(groupClass);
      for (i = 0; i < tablinks.length; i++) {{ tablinks[i].className = tablinks[i].className.replace(" active", ""); }}
      document.getElementById(tabName).style.display = "block";
      if(evt) evt.currentTarget.className += " active";
      
      window.dispatchEvent(new Event('resize'));
    }}

    function fermerPopups() {{
        document.getElementById('PageDetailChanson').style.display = 'none';
        document.getElementById('PageDetailAlbum').style.display = 'none';
        document.getElementById('DashboardPrincipal').style.display = 'block';
    }}

    let vuePrecedenteChanson = 'DashboardPrincipal'; 

    function retourDeChanson() {{
        document.getElementById('PageDetailChanson').style.display = 'none';
        document.getElementById(vuePrecedenteChanson).style.display = 'block';
        window.dispatchEvent(new Event('resize')); 
    }}

    function toggleDetails(idx, btn) {{
        let div = document.getElementById('sc-detail-' + idx);
        if (div.style.display === 'block') {{
            div.style.display = 'none';
            btn.innerText = 'More ⌄';
        }} else {{
            div.style.display = 'block';
            btn.innerText = 'Less ⌃';
        }}
    }}

    document.addEventListener("DOMContentLoaded", () => {{
        document.querySelectorAll('.table-listeners tbody tr').forEach(row => {{
            if (row.cells[1] && row.cells[1].innerText.includes('Ariana Grande')) {{
                row.style.backgroundColor = '#d1ede3';
                row.style.borderLeft = '5px solid #257059';
                row.cells[1].innerText = 'Ariana Grande';
            }}
        }});
    }});

    document.querySelectorAll('.sortable th').forEach(th => {{
        th.addEventListener('click', () => {{
            const table = th.closest('table');
            const tbody = table.querySelector('tbody');
            const index = Array.from(th.parentNode.children).indexOf(th);
            const isAscending = th.classList.contains('asc');
            
            table.querySelectorAll('th').forEach(t => t.classList.remove('asc', 'desc'));
            th.classList.toggle('asc', !isAscending);
            th.classList.toggle('desc', isAscending);
            
            const rows = Array.from(tbody.querySelectorAll('tr'));
            rows.sort((a, b) => {{
                let valA = a.children[index].textContent.trim(); 
                let valB = b.children[index].textContent.trim();
                let numA = parseFloat(valA.replace(/,/g, '').replace('+', '').replace(' days', ''));
                let numB = parseFloat(valB.replace(/,/g, '').replace('+', '').replace(' days', ''));
                if (!isNaN(numA) && !isNaN(numB)) return isAscending ? numA - numB : numB - numA;
                return isAscending ? valA.localeCompare(valB) : valB.localeCompare(valA);
            }});
            tbody.append(...rows);
        }});
    }});

    const datesGlobal = {dates_js};
    
    function getCroppedTimeline(songDates, songVals, globalDates) {{
        let premiereDate = songDates[0]; 
        let startIndex = globalDates.indexOf(premiereDate);
        if (startIndex === -1) startIndex = 0;
        
        let croppedDates = globalDates.slice(startIndex);
        let alignedData = croppedDates.map(gDate => {{
            let idx = songDates.indexOf(gDate);
            return idx !== -1 ? songVals[idx] : null; 
        }});
        return {{ labels: croppedDates, data: alignedData }};
    }}

    function getAlignedData(songDates, songVals, globalDates) {{
        return globalDates.map(gDate => {{
            let idx = songDates.indexOf(gDate);
            return idx !== -1 ? songVals[idx] : null;
        }});
    }}

    new Chart(document.getElementById('chartTotalGlobal').getContext('2d'), {{
        type: 'line', data: {{ labels: datesGlobal, datasets:[{{ label: 'Total Streams', data: {streams_total_js}, borderColor: '#257059', backgroundColor: 'rgba(37, 112, 89, 0.2)', borderWidth: 3, fill: true, tension: 0.3, spanGaps: true }}] }},
        options: {{ responsive: true, maintainAspectRatio: false }}
    }});
    new Chart(document.getElementById('chartDailyGlobal').getContext('2d'), {{
        type: 'line', data: {{ labels: datesGlobal, datasets:[{{ label: 'Daily Streams', data: {streams_daily_js}, borderColor: '#d9534f', backgroundColor: 'rgba(217, 83, 79, 0.2)', borderWidth: 3, fill: true, tension: 0.3, spanGaps: true }}] }},
        options: {{ responsive: true, maintainAspectRatio: false }}
    }});

    new Chart(document.getElementById('chartMarketShare').getContext('2d'), {{
        type: 'doughnut',
        data: {{
            labels: {market_labels_js},
            datasets: [{{ data: {market_data_js}, backgroundColor: ['#164a39','#1e5d4a','#257059','#2d866a','#359c7b','#3eb28d','#50c29f','#67cdad','#7fdbbd','#97e9ce','#cccccc'], borderWidth: 2 }}]
        }},
        options: {{ responsive: true, maintainAspectRatio: false, plugins: {{ legend: {{ position: 'right' }} }} }}
    }});

    const historique_chansons = {historique_chansons_js};
    let graphTotal = null, graphDaily = null, graphDaily7d = null, graphCompare = null;

    const songKeys = Object.keys(historique_chansons).sort((a,b) => historique_chansons[a].titre.localeCompare(historique_chansons[b].titre));
    const sel1 = document.getElementById('songSelect1');
    const sel2 = document.getElementById('songSelect2');
    songKeys.forEach(k => {{ sel1.add(new Option(historique_chansons[k].titre, k)); sel2.add(new Option(historique_chansons[k].titre, k)); }});
    if(songKeys.length > 1) sel2.selectedIndex = 1;

    function updateComparator() {{
        let d1 = historique_chansons[sel1.value];
        let d2 = historique_chansons[sel2.value];
        if (graphCompare) graphCompare.destroy();
        
        graphCompare = new Chart(document.getElementById('chartComparator').getContext('2d'), {{
            type: 'line',
            data: {{
                labels: datesGlobal,
                datasets:[
                    {{ label: d1.titre, data: getAlignedData(d1.dates, d1.daily, datesGlobal), borderColor: '#257059', backgroundColor: '#257059', borderWidth: 3, spanGaps: true, tension: 0.3 }},
                    {{ label: d2.titre, data: getAlignedData(d2.dates, d2.daily, datesGlobal), borderColor: '#d9534f', backgroundColor: '#d9534f', borderWidth: 3, spanGaps: true, tension: 0.3 }}
                ]
            }},
            options: {{ responsive: true, maintainAspectRatio: false }}
        }});
    }}
    updateComparator();

    function afficherDetailsChanson(uid) {{
        if (document.getElementById('PageDetailAlbum').style.display === 'block') {{
            vuePrecedenteChanson = 'PageDetailAlbum';
        }} else {{
            vuePrecedenteChanson = 'DashboardPrincipal';
        }}

        document.getElementById('DashboardPrincipal').style.display = 'none';
        document.getElementById('PageDetailAlbum').style.display = 'none';
        document.getElementById('PageDetailChanson').style.display = 'block';
        document.getElementById('defaultSong').click();
        
        const donnees = historique_chansons[uid];
        document.getElementById('TitreChansonDetail').innerText = "📈 " + donnees.titre;

        if (graphTotal) graphTotal.destroy();
        if (graphDaily) graphDaily.destroy();
        if (graphDaily7d) graphDaily7d.destroy();

        let tlTotal = getCroppedTimeline(donnees.dates, donnees.streams, datesGlobal);
        let tlDaily = getCroppedTimeline(donnees.dates, donnees.daily, datesGlobal);
        let tl7d = getCroppedTimeline(donnees.dates, donnees.daily_7d, datesGlobal);

        graphTotal = new Chart(document.getElementById('chartChansonTotal').getContext('2d'), {{
            type: 'line', data: {{ labels: tlTotal.labels, datasets:[{{ label: 'Total Streams', data: tlTotal.data, borderColor: '#257059', backgroundColor: 'rgba(37,112,89,0.2)', borderWidth: 3, fill: true, tension: 0.3, spanGaps: true }}] }},
            options: {{ responsive: true, maintainAspectRatio: false }}
        }});
        graphDaily = new Chart(document.getElementById('chartChansonDaily').getContext('2d'), {{
            type: 'line', data: {{ labels: tlDaily.labels, datasets:[{{ label: 'Daily Streams', data: tlDaily.data, borderColor: '#d9534f', backgroundColor: 'rgba(217,83,79,0.2)', borderWidth: 3, fill: true, tension: 0.3, spanGaps: true }}] }},
            options: {{ responsive: true, maintainAspectRatio: false }}
        }});
        graphDaily7d = new Chart(document.getElementById('chartChansonDaily7d').getContext('2d'), {{
            type: 'line', data: {{ labels: tl7d.labels, datasets:[{{ label: 'Moyenne 7 Jours (Lissé)', data: tl7d.data, borderColor: '#2980b9', backgroundColor: 'rgba(41,128,185,0.2)', borderWidth: 3, fill: true, tension: 0.4, spanGaps: true }}] }},
            options: {{ responsive: true, maintainAspectRatio: false }}
        }});
        window.scrollTo(0, 0);
    }}

    const albums_js_data = {albums_js_data_json};
    let graphAlbumTotal = null, graphAlbumDaily = null;

    function afficherDetailsAlbum(albumIndex, mode = 'perf') {{
        document.getElementById('DashboardPrincipal').style.display = 'none';
        document.getElementById('PageDetailChanson').style.display = 'none';
        document.getElementById('PageDetailAlbum').style.display = 'block';
        
        // Cache toutes les tracklists existantes
        document.querySelectorAll('.album-tracklist-content').forEach(el => el.style.display = 'none');
        document.querySelectorAll('.album-tracklist-pred-content').forEach(el => el.style.display = 'none');
        
        // Affiche la bonne tracklist pour cet album spécifique
        document.getElementById('tracklist-album-' + albumIndex).style.display = 'block';
        document.getElementById('tracklist-pred-album-' + albumIndex).style.display = 'block';
        
        const donnees = albums_js_data[albumIndex];
        document.getElementById('TitreAlbumDetail').innerText = "💿 " + donnees.titre;

        // Ouvre le bon sous-onglet selon d'où l'on vient (Overview ou Prédictions)
        if(mode === 'pred') {{
            document.getElementById('btnAlbumPred').click();
        }} else {{
            document.getElementById('btnAlbumPerf').click();
        }}

        if (graphAlbumTotal) graphAlbumTotal.destroy();
        if (graphAlbumDaily) graphAlbumDaily.destroy();

        let tlTotal = getCroppedTimeline(donnees.dates, donnees.streams, datesGlobal);
        let tlDaily = getCroppedTimeline(donnees.dates, donnees.daily, datesGlobal);

        graphAlbumTotal = new Chart(document.getElementById('chartAlbumTotal').getContext('2d'), {{
            type: 'line', data: {{ labels: tlTotal.labels, datasets:[{{ label: 'Total Streams (Album)', data: tlTotal.data, borderColor: '#8e44ad', backgroundColor: 'rgba(142,68,173,0.2)', borderWidth: 3, fill: true, tension: 0.3, spanGaps: true }}] }},
            options: {{ responsive: true, maintainAspectRatio: false }}
        }});
        graphAlbumDaily = new Chart(document.getElementById('chartAlbumDaily').getContext('2d'), {{
            type: 'line', data: {{ labels: tlDaily.labels, datasets:[{{ label: 'Daily Streams (Album)', data: tlDaily.data, borderColor: '#e67e22', backgroundColor: 'rgba(230,126,34,0.2)', borderWidth: 3, fill: true, tension: 0.3, spanGaps: true }}] }},
            options: {{ responsive: true, maintainAspectRatio: false }}
        }});
        window.scrollTo(0, 0);
    }}

    new Chart(document.getElementById('chartListenersGlobal').getContext('2d'), {{
        type: 'line', data: {{ labels: {list_dates_js}, datasets:[{{ label: "Monthly Listeners", data: {list_vals_js}, borderColor: '#8e44ad', backgroundColor: 'rgba(142, 68, 173, 0.2)', borderWidth: 3, fill: true, tension: 0.3, spanGaps: true }}] }},
        options: {{ responsive: true, maintainAspectRatio: false }}
    }});
    // 💡 SCRIPT POUR LE SÉLECTEUR D'ANNÉE INVISIBLE
    // 💡 SCRIPT POUR LE SÉLECTEUR D'ANNÉE INVISIBLE
    function changeDashboardYear(year) {{
        // On cache toutes les années
        document.querySelectorAll('.year-tracker-block').forEach(el => el.style.display = 'none');
        document.querySelectorAll('.year-top10-block').forEach(el => el.style.display = 'none');
        
        // On affiche uniquement l'année sélectionnée
        let tBlock = document.getElementById('tracker-year-' + year);
        if(tBlock) tBlock.style.display = 'flex';
        
        let topBlock = document.getElementById('top10-year-' + year);
        if(topBlock) topBlock.style.display = 'flex';
    }}
    </script>
</body>
</html>
"""

with open("index.html", "w", encoding="utf-8") as f:
    f.write(html_content)

print("✅ Dashboard mis à jour : Les trous dans les dates sont parfaitement comblés sur tous les graphiques !")
