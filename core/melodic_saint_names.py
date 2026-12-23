"""Banco de títulos para repeticiones de Melodic Saint.

La primera publicación de un beat usa su propio nombre. Al repetirse, el título toma un nombre
del banco que el canal nunca usó; el nombre original queda en la descripción (ficha de Payhip).
"""
import hashlib
import re

# Uno por línea; solo letras A-Z y espacios (la letra cursiva del título no cubre otra cosa).
BANK = tuple(line.strip() for line in """
Empty Passenger Seat
Unread At Midnight
Porch Swing Silence
Faded Hoodie Sleeves
Last Train Home
Rain On Glass
Sleeping With Ghosts
Cold Side Of Bed
Streetlight Confessions
Quiet Car Ride
Yellow Kitchen Light
Your Old Sweater
Missed Your Call
Dial Tone Lullaby
Burnt Out Candles
Coffee Gone Cold
Half Written Apology
Nights Like These
The Long Way Back
Bedroom Window Rain
Photographs In Drawers
Still Your Number
Parking Lot Goodbyes
Winter Without You
Summer We Lost
Autumn In Pieces
April Never Stayed
November Heart
December Windows
January Silence
Heavy Morning Air
Sunday Without You
Friday Night Alone
Three Missed Calls
Blue Screen Glow
Muted Group Chat
Deleted Voice Notes
Seen But Silent
Typing Then Gone
Saved Draft Feelings
Old Ringtone
Static In My Chest
Low Battery Love
Airplane Mode Heart
No Signal Here
Echo In The Hallway
Footsteps On Stairs
Door Left Open
Keys On The Table
Two Cups One Gone
Unmade Bed
Borrowed Lighter
Empty Coat Hook
Dust On Frames
Creased Polaroid
Ticket Stubs
Pressed Flowers
Wilted Roses
Dry Bouquet
Broken Music Box
Loose Guitar String
Worn Fretboard
Six String Confession
Acoustic Hurt
Minor Chord Memory
Slow Fingerpicking
Open Tuning Heart
Nylon String Nights
Fret Buzz Lullaby
Capo Third Fret
Melody You Hummed
Song You Skipped
Our Old Playlist
Side B Sorrow
Tape Hiss Memories
Vinyl Crackle Love
Rewind The Summer
Pause Before Leaving
Repeat One Goodbye
Shuffle Back To You
Chorus Without You
Unfinished Verse
Bridge We Burned
Hooked On Yesterday
Sleepless In Blue
Awake Until Four
Restless Pillow
Ceiling Fan Thoughts
Counting Headlights
Passing Headlights
Highway After Dark
Exit I Missed
Gas Station Flowers
Rearview Regrets
Fogged Up Windows
Backseat Daydreams
Long Drive Nowhere
Mile Marker Memory
Bus Stop Heartache
Platform Nine Goodbye
Departure Board
Window Seat Sorrow
Boarding Without You
Postcard Never Sent
Stamped And Forgotten
Letter In Pencil
Ink That Bled
Margins Full Of You
Torn Out Page
Diary Under Mattress
Crossed Out Name
Initials In Cement
Carved In Oak
Faded Tattoo Promise
Friendship Bracelet
Ring On Nightstand
Locket Left Behind
Silver Chain Memory
Loose Change Wishes
Penny In Fountain
Wishbone Snapped
Birthday Without Candles
New Year Alone
Snow On Rooftops
Frost On Windshield
First Snow Without You
Thunder Before Sleep
Storm Passing Slowly
Drizzle And Doubt
Puddles Under Neon
Fog Over Water
Grey Morning Tide
Low Tide Feelings
Salt On My Lips
Lighthouse Gone Dark
Paper Boat Drifting
River Took Your Name
Swing Set Rust
Childhood Bedroom
Hometown Feels Smaller
Old Neighborhood
Corner Store Summer
Rooftop In August
Fire Escape Talks
Balcony Cigarette Smoke
Laundromat At Night
Diner Booth Silence
Jukebox Heartbreak
Motel Vacancy Sign
Room Twelve
Hallway Light On
Waiting Up Again
You Never Texted
Where You Went
When You Were Mine
Before You Changed
After The Laughter
Between Two Silences
Almost Said It
Words I Swallowed
Things Left Unsaid
Apology Too Late
Promise In Passing
Lies We Liked
Truth At Sunrise
Honest When Drunk
Sober Thoughts Of You
Numb By Morning
Smile For Strangers
Pretending I Healed
Healing Out Loud
Slowly Getting Better
Learning To Leave
Letting The Phone Ring
Walking Past Your Street
Avoiding Our Spot
Your Side Of Town
Mutual Friends
Strangers With History
Familiar Stranger
Someone Else Now
Better Without Me
Happier In Photos
Changed Your Hair
New Name On Screen
Blocked But Remembered
Archived Chats
Memory Full
Screenshot Of Forever
Cracked Phone Screen
Wallpaper Still You
Password Is Your Name
Location Turned Off
Last Seen Recently
Read At Two
Reply Never Came
Your Silent Treatment
Cold Shoulder Season
Distance Grew Quietly
Drifting Room Apart
Same Bed Strangers
Dinner Without Talking
Looking Through Me
Forgot Our Anniversary
Fell Out Slowly
Love Ran Late
Right Person Wrong Year
Bad Timing Again
Almost Was Enough
Nearly Forever
Temporary Home
Borrowed Time Together
Hourglass Running Low
Stopped Clock
Watch Stuck At Nine
Calendar Still October
Days Blur Together
Weeks Without Sleep
Year Of Quiet
Forever Had An End
Where Summer Went
Sunset Took Its Time
Golden Hour Ache
Purple Sky Goodbye
Moon Followed Me Home
Stars Looked Different
Night Swim Memory
Fireflies In Jars
Sparklers Burning Out
Ferris Wheel Stuck
Carousel Slowing Down
Fairground Closed
Balloon Let Go
Kite With No String
Feather On Windowsill
Wings Too Tired
Sparrow At The Window
Black Butterfly
Moth To Your Porch
Wolf In My Chest
Hollow Tree
Roots Without Rain
Leaves Falling Early
Garden Gone Grey
Weeds Where We Sat
Bench With Our Initials
Park After Closing
Empty Bleachers
Locker Note
Back Row Daydream
Yearbook Signature
Graduation Photo
Moving Boxes
Last Box Taped
For Sale Sign
Keys Returned
Forwarding Address
Unfamiliar Ceiling
New City Same Ache
Skyline Without You
Crowded And Alone
Loud Room Quiet Mind
Party Left Early
Kitchen Floor At Three
Bathroom Mirror Talks
Tired Eyes
Heavy Eyelids
Heart On Mute
Bruised But Breathing
Stitches In Time
Scar You Left
Ache That Stayed
Weight Of Maybe
Shadow Of Us
Ghost Of July
Haunted By Laughter
Perfume On Pillow
Cologne On Collar
Lipstick On Mug
Fingerprints On Glass
Your Handwriting
Voice I Forgot
Name I Whisper
Face In Crowds
Dreaming You Back
Woke Up Reaching
Nightmare Of Leaving
Lullaby For Regret
Hymn For Us
Prayer At Midnight
Candle For Yesterday
Ashes Of August
Smoke Where Home Was
Matches In Pocket
Flame Burned Blue
Cinders And Silk
Velvet Goodbye
Glass Half Gone
Shattered Snow Globe
Porcelain Smile
Marble Tears
Copper Sky
Rusted Swing Gate
Chain Link Summer
Cracks In Pavement
Chalk Washed Away
Sidewalk Drawings
Lemonade Stand Days
Bicycle Left Outside
Training Wheels
Treehouse Secrets
Blanket Fort Promises
Glow Stars Fading
Night Light Burned Out
Teddy Bear Stitches
Old Home Videos
Camcorder Summer
Developing Film
Overexposed Memory
Blurry Last Photo
Red Eye Flight
Snowed In Alone
Power Went Out
Candlelit Waiting
Radio Between Stations
Late Night Broadcast
Song On The Radio
Humming In Traffic
Red Light Tears
Green Light Gone
Turn Signal Blinking
Spare Key Still
Doorbell Never Rings
Porch Steps Waiting
Mailbox Stays Empty
""".strip().splitlines())


def _key(name):
    return re.sub(r'[^a-z0-9]', '', str(name).casefold())


def used_names(history):
    """Nombres que ya salieron en un título: los propios y los tomados del banco."""
    return {_key(row[field]) for row in history for field in ('beat_name', 'title_name') if row.get(field)}


def unused(history, beat_names):
    taken = used_names(history) | {_key(name) for name in beat_names}
    return [name for name in BANK if _key(name) not in taken]


def pick(beat, history, beat_names):
    """None en la primera publicación (usa su nombre); en una repetición, un nombre del banco.

    Si el banco se agotó, el canal no se frena: vuelve el nombre del banco usado hace más tiempo.
    """
    if not any(row.get('beat_id') == beat['id'] or _key(row.get('beat_name', '')) == _key(beat['name'])
               for row in history):
        return None
    pool = unused(history, beat_names)
    if pool:
        return min(pool, key=lambda name: hashlib.sha256(
            f'names:{len(history)}:{beat["id"]}:{name}'.encode()).hexdigest())
    current = {_key(name) for name in beat_names}
    last = {_key(row['title_name']): row['day'] for row in history if row.get('title_name')}
    return min((name for name in BANK if _key(name) not in current),
               key=lambda name: (last.get(_key(name), ''), name))
