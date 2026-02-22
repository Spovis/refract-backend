import sqlite3

sentence_list = [
    "Nobody loves a pig wearing lipstick.",
    "I was fishing for compliments and accidentally caught a trout.",
    "Dan ate the clouds like cotton candy.",
    "He was disappointed when he found the beach to be so sandy and the sun so sunny.",
    "She was the type of girl who wanted to live in a pink house.",
    "The light in his life was actually a fire burning all around him.",
    "Even though he thought the world was flat he didn't see the irony of wanting to travel around the world.",
    "She only paints with bold colors; she does not like pastels.",
    "The white water rafting trip was suddenly halted by the unexpected brick wall.",
    "Sarah ran from the serial killer holding a jug of milk.",
    "It was obvious she was hot, sweaty, and tired.",
    "The lyrics of the song sounded like fingernails on a chalkboard.",
    "Two more days and all his problems would be solved.",
    "The best part of marriage is animal crackers with peanut butter.",
    "The rain pelted the windshield as the darkness engulfed us.",
    "At that moment I was the most fearsome weasel in the entire swamp.",
    "Flash photography is best used in full sunlight.",
    "Thigh-high in the water, the fisherman's hope for dinner soon turned to despair.",
    "You can't compare apples and oranges, but what about bananas and plantains?",
    "As the rental car rolled to a stop on the dark road, her fear increased by the moment.",
    "There should have been a time and a place, but this wasn't it.",
    "David subscribes to the 'stuff your tent into the bag' strategy over nicely folding it.",
    "I want a giraffe, but I'm a turtle eating waffles.",
    "Her daily goal was to improve on yesterday.",
    "A song can make or ruin a person's day if they let it get to them.",
    "They ran around the corner to find that they had traveled back in time.",
    "She wanted to be rescued, but only if it was Tuesday and raining.",
    "Please wait outside of the house.",
    "It's a skateboarding penguin with a sunhat!",
    "The fox in the tophat whispered into the ear of the rabbit.",
    "Tuesdays are free if you bring a gnome costume.",
    "The bug was having an excellent day until he hit the windshield.",
    "The blinking lights of the antenna tower came into focus just as I heard a loud snap.",
    "25 years later, she still regretted that specific moment.",
    "I just wanted to tell you I could see the love you have for your child by the way you look at her.",
    "I'll have you know I've written over fifty novels",
    "The sign said there was road work ahead so he decided to speed up.",
    "The beach was crowded with snow leopards.",
    "The light that burns twice as bright burns half as long.",
    "He strives to keep the best lawn in the neighborhood.",
    "He decided water-skiing on a frozen lake wasn't a good idea.",
    "She wondered what his eyes were saying beneath his mirrored sunglasses.",
    "Toddlers feeding raccoons surprised even the seasoned park ranger.",
    "The spa attendant applied the deep cleaning mask to the gentleman's back.",
    "Greetings from the galaxy MACS0647-JD, or what we call home.",
    "Nancy was proud that she ran a tight shipwreck.",
    "He didn't understand why the bird wanted to ride the bicycle.",
    "With a single flip of the coin, his life changed forever.",
    "Best friends are like old tomatoes and shoelaces.",
    "He learned the important lesson that a picnic at the beach on a windy day is a bad idea.",
]


def main():
    conn = sqlite3.connect("source.db")
    conn.execute(
        """
CREATE TABLE IF NOT EXISTS source (
    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT DEFAULT NULL
);
"""
    )
    for key, value in enumerate(sentence_list):
        key += 100
        conn.execute(
            "INSERT OR IGNORE INTO source (item_id, text) VALUES (?, ?)", (key, value)
        )
    conn.commit()


if __name__ == "__main__":
    main()
