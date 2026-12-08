import os
import base64
from pathlib import Path
import streamlit as st
from assistant import reply, blocked, REFUSAL
from steam import search_games, game_details

AVATAR = str(Path(__file__).parent / 'assets' / 'lord_gabe.png')
st.set_page_config(page_title="Lord Gabe's Wise Words", page_icon=AVATAR, layout='wide')
st.markdown("""<style>
.block-container {max-width: 1100px; padding-top: 2rem;}
.gabe-header {display:flex; align-items:center; gap:24px; padding:12px 0 22px; border-bottom:1px solid #77613e; margin-bottom:20px;}
.gabe-header img {width:110px; height:auto; image-rendering:pixelated;}
.gabe-header h1 {color:#ebcf92; font-size:clamp(24px,4vw,38px); margin:4px 0; padding:0;}
.gabe-header small {color:#c6a665;}
.gabe-header p {color:#b9c5d3; margin:0;}
[data-testid="stVerticalBlockBorderWrapper"] {border:1px solid #b89550; border-radius:9px;}
[data-testid="stChatMessage"] {border:1px solid #b89550; border-radius:9px; background:#1c2b3d; margin-bottom:8px;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {background:#293548;}
[data-testid="stChatMessage"] img {image-rendering:pixelated;}
.stTabs [data-baseweb="tab-list"] {gap:8px;}
.stTabs [data-baseweb="tab"] {flex:1; justify-content:center; border:1px solid #b89550; border-radius:6px; color:#ebcf92; padding:8px;}
.stTabs [aria-selected="true"] {background:#34465b;}
/* Thin gold outlines, with brighter focus for keyboard navigation. */
[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stForm"], [data-testid="stExpander"] details,
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"],
[data-testid="stChatInput"], [data-testid="stButton"] button,
[data-testid="stDownloadButton"] button, [data-testid="stLinkButton"] a,
[data-testid="stFormSubmitButton"] button {border:1px solid #b89550 !important; border-radius:6px;}
[data-testid="stChatInput"]:focus-within, [data-baseweb="input"]:focus-within,
[data-baseweb="select"]:focus-within, button:focus-visible {outline:2px solid #ebcf92; outline-offset:2px;}
.stTabs [aria-selected="true"] {border-color:#ebcf92;}
</style>""", unsafe_allow_html=True)

@st.cache_data(ttl=600, show_spinner=False)
def lookup(name):
    return search_games(name)

@st.cache_data(ttl=600, show_spinner=False)
def details(appid):
    return game_details(appid)


def get_key():
    try:
        return os.getenv('GROQ_API_KEY') or st.secrets.get('GROQ_API_KEY', '')
    except (FileNotFoundError, KeyError):
        return os.getenv('GROQ_API_KEY', '')


if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'games' not in st.session_state:
    st.session_state.games = []
if 'results' not in st.session_state:
    st.session_state.results = []

avatar_data = base64.b64encode(Path(AVATAR).read_bytes()).decode('ascii')
st.markdown(f"""<div class="gabe-header"><img src="data:image/png;base64,{avatar_data}" alt="Lord Gabe"><div><small>STEAM AI ASSISTANCE SCOUT</small><h1>Lord Gabe's Wise Words</h1><p>Your guide to the vast Steam library.</p></div></div>""", unsafe_allow_html=True)
left, main = st.columns([1, 2.1], gap='medium')
with left, st.container(border=True):
    st.markdown('**Player Profile**')
    cpu = st.text_input('Processor', placeholder='Your CPU')
    gpu = st.text_input('Graphics card', placeholder='Your GPU')
    ram = st.selectbox('Memory (RAM)', ['Not specified', '4 GB', '8 GB', '16 GB', '32 GB', '64 GB'])
    budget = st.number_input('Gold pouch (PHP, 0 = unspecified)', min_value=0, max_value=20000, step=100, value=None, placeholder='Unspecified')
    genre = st.selectbox('Favorite genre', ['Any genre', 'Action', 'Adventure', 'RPG', 'Simulation', 'Strategy', 'Horror', 'Co-op', 'Indie'])
    genres = [] if genre == 'Any genre' else [genre]
    with st.expander('AI settings'):
        model = st.text_input('Groq model ID', value='llama-3.3-70b-versatile')
        temperature = st.slider('Creativity', 0.0, 1.0, 0.5, 0.1)
    if st.button('New adventure'):
        st.session_state.messages = []
        st.session_state.games = []
        st.session_state.results = []
        st.rerun()
    export = '\n\n'.join(m['role'].upper() + ': ' + m['content'] for m in st.session_state.messages)
    st.download_button('Export chat', export, 'saas_chat.txt', disabled=not export)
    st.caption('Steam prices may change. Compatibility is an estimate.')

profile = {'cpu': cpu, 'gpu': gpu, 'ram': ram, 'genres': genres, 'budget_php': budget if budget is not None else 'Unspecified'}
with main:
    chat, explorer = st.tabs(['Quest Log', 'Game Library'])
with explorer:
    st.subheader('Game Library')
    with st.form('search'):
        name = st.text_input('Search for a Steam game')
        submitted = st.form_submit_button('Search Steam')
    if submitted and name.strip():
        try:
            st.session_state.results = lookup(name.strip())
            if not st.session_state.results:
                st.info('No matching games found.')
        except Exception:
            st.session_state.results = []
            st.warning('Steam search is unavailable. Try again later.')
    for item in st.session_state.results:
        if st.button(item['name'], key='game_' + str(item['id'])):
            try:
                game = details(item['id'])
                if game:
                    if not any(g['appid'] == game['appid'] for g in st.session_state.games):
                        st.session_state.games = (st.session_state.games + [game])[-2:]
                else:
                    st.warning('Game details unavailable.')
            except Exception:
                st.warning('Unable to retrieve Steam details.')
    if st.session_state.games:
        st.caption('Selected games are shared with the AI. Up to two games are kept for comparison.')
        if st.button('Clear selected games'):
            st.session_state.games = []
            st.rerun()
        for game in st.session_state.games:
            with st.expander(game['name'] + ' | ' + game['price'], expanded=True):
                if game.get('header_image'):
                    st.image(game['header_image'])
                st.write(game['genres'])
                st.write('**Minimum:**', game['minimum'])
                st.write('**Recommended:**', game['recommended'])
                st.link_button('View on Steam', game['url'])
        if len(st.session_state.games) == 2:
            st.table([{'Game': g['name'], 'Price': g['price'], 'Genre': g['genres']} for g in st.session_state.games])

with chat:
    st.caption('Speak with the guardian of the library.')
    with st.chat_message('assistant', avatar=AVATAR):
        st.markdown('**Lord Gabe**')
        st.write('Welcome, traveler! Looking for your next adventure, checking your equipment, or just here to chill?')
    for message in st.session_state.messages:
        with st.chat_message(message['role'], avatar=AVATAR if message['role'] == 'assistant' else None):
            st.markdown('**Lord Gabe**' if message['role'] == 'assistant' else '**You**')
            st.markdown(message['content'])
    prompt = st.chat_input('Speak, traveler...')
    if prompt:
        with st.chat_message('user'):
            st.markdown(prompt)
        with st.chat_message('assistant', avatar=AVATAR):
            if blocked(prompt + ' ' + cpu + ' ' + gpu):
                answer = REFUSAL
            elif not get_key():
                answer = 'Configure your Groq API key in .streamlit/secrets.toml first.'
            else:
                try:
                    with st.spinner('Consulting the game library...'):
                        answer = reply(get_key(), model, st.session_state.messages, prompt, profile, st.session_state.games, temperature)
                except Exception:
                    answer = 'Could not reach the AI. Check your API key, model ID, connection or usage limit.'
            st.markdown(answer)
        st.session_state.messages.extend([{'role': 'user', 'content': prompt}, {'role': 'assistant', 'content': answer}])
        st.rerun()

st.divider()
st.caption('Unofficial fan project • Not affiliated with Valve or Steam')
