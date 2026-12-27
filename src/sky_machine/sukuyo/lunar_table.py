"""Months of the Japanese old calendar (kyureki) from 1872-12-30, day 1 of the last official month.

Japan abolished this calendar on 1873-01-01, and nobody has published it officially since the almanac for
1909. As is usual, the months follow from the true Sun and Moon by the rules of the Tenpo calendar: a month
begins on the day of the new moon, the months with the equinoxes and solstices are the 2nd, 5th, 8th and
11th, and a leap month is one in which the Sun enters no new sign. The day is that of Japan Standard Time,
and before 1888 that of Tokyo mean time (UTC+9:19:01), which the almanacs of those years used.

``tests/test_sukuyo.py`` calculates the table again from the engine's Sun and Moon. The new moons and solar
terms closest to midnight were compared with the National Astronomical Observatory of Japan. Do not replace
the table with a Chinese calendar: some month starts and leap months differ.

``MONTH_LENGTHS`` and ``MONTH_LABELS`` are written as in :mod:`sky_machine.ziwei.lunar_table`.
"""

START = "1872-12-30"
START_YEAR = 1872
MONTH_LENGTHS = (
    "1001010110110100101010111010100010111011010001011011100100101011101010010101101101010010110101101001"
    "0101011011010010101011101001010011101101000101101110100010101110101001010111010100101011011010010101"
    "0110101010101010110101100101010110110010010110111001001010111010100101011101010010101101101001010101"
    "1011001010101011010101010101011010101001011011010100101011101010010101110101001010110110100101010111"
    "0100101010110101010101010110101010101010101101010010110110101001010111010100100111011010010011011101"
    "0010010111011001010011011010101010101011010101001011011010100101011101010010101101101001001101110100"
    "1001011101100100101101101010100110101101010010110101101010010101101101001010110110100100110111010010"
    "0101110110010010110111001001010111010100101011011010100101011011010100101011011010010101011101001001"
    "0111011001001011011100100101011101010010101101101001010101101101001010101101101001010101101100100101"
    "1101100100101101110010010101110101001010111010100101011011010010101011010101010101011010101010011011"
    "0110010010110111001001010111010100101011101010010101101101001010101101010101010101101010101010101101"
    "0101001011011010100101011101010010101110101001001110110100100110110110010101011010101010101010110101"
    "0100110101101010010101110101001010111010100100111011010010011011101001001011101010101001101101010100"
    "1101011010101001011011010100101011011010010011011101001001101110100100101110110010010110110101001010"
    "1101101010010110101101010010101101101001010110110100100110111010010010111011001001011011010100101011"
    "1010100101011011010100101011010110100101011011010010011011101001001011101100100101101110010010101110"
    "1010010101101101001010101101010101010101101100101010101101100100101110110010010110111001001010111010"
    "1001010110110100101010111010010101011010101010101010110101010010111010101001011011010100101011101010"
    "0101011101010010101101101001010101101010101010101101010101010101101010100101101101010010101110101001"
    "0101110101001001110110100100110110110010011010110101010101010110101010010110110101001010111010100101"
    "0111010100100110111010010011011101001001011101010100101101101010100101101101010100101101101010010101"
    "1011010010011011101001001011110100100101110110010010110110101001010110110101001010110110101001010110"
    "1101001010101110100100110111010010010111011001001011011010100101011101010010101101011001010101101011"
    "0010101011011010010011011101001001011101100100101101101010010101110101001010110110100101010110101010"
    "1010101101010101010101101100100101110110010010110111001001010111010100101011011010010101011011001010"
    "1010110101010101010110101010010111010101001011011010100101011101010010101110101001001101110100101010"
    "1101010101010101101010101001101101010100101101101010010101110101001001111010100100110111010010011011"
    "0101010011010110101010101010110101010010110110101001010111010100101011101010010011011101001001101110"
    "100100101110101010010"
)
MONTH_LABELS = (
    "labcdefFghijklabcdefghijklabcdefghijklabcdeEfghijklabcdefghijklabcdefghijklabcCdefghijklabcdefghijkl"
    "abcdefgGhijklabcdefghijklabcdefghijklabcdeEfghijklabcdefghijklabcdefghijklabcdDefghijklabcdefghijkla"
    "bcdefghijklLabcdefghijklabcdefghijklabcdefFghijklabcdefghijklabcdefghijklabcdeEfghijklabcdefghijklab"
    "cdefghijklabcCdefghijklabcdefghijklabcdefghHijklabcdefghijklabcdefghijklabcdeEfghijklabcdefghijklabc"
    "defghijklabcdDefghijklabcdefghijklabcdefghijklabBcdefghijklabcdefghijklabcdefFghijklabcdefghijklabcd"
    "efghijklabcdeEfghijklabcdefghijklabcdefghijklabBcdefghijklabcdefghijklabcdefgGhijklabcdefghijklabcde"
    "fghijklabcdeEfghijklabcdefghijklabcdefghijklabcdDefghijklabcdefghijklabcdefghijklabBcdefghijklabcdef"
    "ghijklabcdefFghijklabcdefghijklabcdefghijklabcdeEfghijklabcdefghijklabcdefghijklabcCdefghijklabcdefg"
    "hijklabcdefgGhijklabcdefghijklabcdefghijklabcdefFghijklabcdefghijklabcdefghijklabcdDefghijklabcdefgh"
    "ijklabcdefghijklabBcdefghijklabcdefghijklabcdefgGhijklabcdefghijklabcdefghijklabcdeEfghijklabcdefghi"
    "jklabcdefghijklabcCdefghijklabcdefghijklabcdefghHijklabcdefghijklabcdefghijklabcdefFghijklabcdefghij"
    "klabcdefghijklabcdDefghijklabcdefghijklabcdefghijklabcCdefghijklabcdefghijklabcdefgGhijklabcdefghijk"
    "labcdefghijklabcdeEfghijklabcdefghijklabcdefghijklabcdDefghijklabcdefghijklabcdefghHijklabcdefghijkl"
    "abcdefghijklabcdefFghijklabcdefghijklabcdefghijklabcdDefghijklabcdefghijklabcdefghijJklabcdefghijkla"
    "bcdefghijklabcdefFghijklabcdefghijklabcdefghijklabcdeEfghijklabcdefghijklabcdefghijklabcCdefghijklab"
    "cdefghijklabcdefghHijklabcdefghijklabcdefghijklabcdeEfghijklabcdefghijklabcdefghijklabcdDefghijklabc"
    "defghijklabcdefghijklabBcdefghijklabcdefghijklabcdefgGhijklabcdefghijklabcdefghijklabcdeEfghijklabcd"
    "efghijklabcdefghijklabcCdefghijklabcdefghijklabcdefghiIjklabcdefghijklabcdefghijklabcdeEfghijklabcde"
    "fghijklabcdefghijklabcdDefghijklabcdefghijklabcdefghijklabBcdefghijklabcdefghijklabcdefFghijklabcdef"
    "ghijklabcdefghijklabcdeEfghijklabcdefghijklabcdefghijklabcCdefghijklabcdefghijklabcdefghijkKlabcdefg"
    "hijklabcdefghijklabcdefFghijklabcdefghijklabcdefghijklabcdeEfghijklabcdefghijklabcdefghijklabBcdefgh"
    "ijklabcdefghijklabcdefgGhijklabcdefghijklabcdefghijklabcdeEfghijklabcdefghijklabcdefghijklabcCdefghi"
    "jklabcdefghijklabcdefghHijklabcdefghijklabcdefghijklabcdefFghijklabcdefghijklabcdefghijklabcdDefghij"
    "klabcdefghijklabcdefghijklabcCdefghijklabcdefghijklabcdefgGhijklabcdefghijklabcdefghijklabcdeEfghijk"
    "labcdefghijklabcdefghijklabcdDefghijklabcdefghijklabcdefghHijklabcdefghijklabcdefghijklabcdefFghijkl"
    "abcdefghijklabcdefghijklabcdDefghijklabcdefghijklabcdefghijklabcCdefghijklabcdefghijklabcdefgGhijkla"
    "bcdefghijklabcdefghijklabcdeEfghijklabcdefghijklabcdefghijklabcdDefghijklabcdefghijklabcdefghHijklab"
    "cdefghijklabcdefghijklabcdefFghijklabcdefghijklabcdefghijklabcdDefghijklabcdefghijklabcdefghijklabcC"
    "defghijklabcdefghijkl"
)

#: Months that may begin on another day: first day here → (the other first day, reason).
OTHER_STARTS = {
    "1884-04-26": ("1884-04-25", "tokyo_time"),
    "2044-11-19": ("2044-11-20", "future_new_moon"),
    "2051-11-03": ("2051-11-04", "future_new_moon"),
    "2074-08-23": ("2074-08-22", "future_new_moon"),
    "2097-01-14": ("2097-01-13", "future_new_moon"),
}

#: The rules give no answer in 2033-34. The table puts the leap month after the 11th; these are the numbers
#: that the same months have if it is put after the 7th or after the 1st instead.
OTHER_NUMBERS_2033 = {
    "2033-08-25": 7,
    "2033-09-23": 8,
    "2033-10-23": 9,
    "2033-11-22": 10,
    "2033-12-22": 12,
    "2034-01-20": 1,
}
