# Answer check

Answer each question from its document only. Return one JSON object that maps each id to a short answer, for example {"D01": "..."}. Write "unclear" if the document does not give exactly one answer.

## D01

Question: What port does the Tidewatch server listen on by default?

~~~
# Tidewatch

Tidewatch collects readings from harbour tide gauges and shows them on a small web dashboard. It was written for volunteer groups that look after one or two gauges and do not want to run a large monitoring system.

## Installation
Tidewatch needs Python 3.10 or newer and about 50 MB of disk space. Install it with pip, then create an empty folder for its data. The first start writes a configuration file into that folder.
- Run `pip install tidewatch` in a virtual environment.
- Run `tidewatch init harbour-data` to create the folder.
- Run `tidewatch serve harbour-data` to start the server.

## Configuration
The server listens on port 8472 unless the configuration file says otherwise. Readings are kept for two years and then reduced to one value per hour. Gauges can send data over HTTP or drop CSV files into the `incoming` folder, which is checked every minute.
Each gauge has a name, a height offset and an alarm level. The offset is added to every reading before it is stored, so a change does not alter older values. Alarms are sent by email and repeat every thirty minutes until someone confirms them on the dashboard.

## Limits
Tidewatch does not predict tides. It only records what the gauges report. Groups that need forecasts usually load the exported CSV files into a separate program.

## Contributing
Bug reports are welcome. Please include the version, the gauge type and a short sample of the data. Pull requests should come with a test and a line in the change log.
~~~

## D02

Question: On which day is the Larkmoor library closed?

~~~
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Larkmoor Community Library</title>
</head>
<body>
<main>
<h1>Larkmoor Community Library</h1>
<p>Larkmoor Community Library is a small public library run by the town and a team of about thirty volunteers. We lend books, board games, garden tools and a few musical instruments.</p>
<h2>Opening hours</h2>
<p>We open at ten in the morning and close at six in the evening. The library is closed on Wednesday, when volunteers repair books and prepare the school boxes. During the summer fair we stay open until eight.</p>
<h2>Membership</h2>
<p>Anyone who lives or works in the valley can join free of charge. Bring a letter with your name and address on it. Children under twelve need the signature of a parent or guardian. A card is valid for three years and can be renewed at the desk.</p>
<ul>
<li>Books can be kept for four weeks.</li>
<li>Games and tools can be kept for one week.</li>
<li>Instruments can be kept for two months after a short introduction.</li>
</ul>
<h2>Events</h2>
<p>The reading circle meets on the first Monday of the month in the back room. New members do not have to finish the book before they come. The repair table, where neighbours help each other mend lamps, toys and bicycles, takes place every second Saturday. Coffee is free, and cake is welcome.</p>
<h2>Getting here</h2>
<p>The library stands next to the old mill, two minutes from the bus stop. There is a ramp at the side entrance and a bell for anyone who needs help with the door. Bicycles can be left in the yard. Cars should use the car park behind the church, because the lane is narrow.</p>
</main>
</body>
</html>
~~~

## D03

Question: What is the maximum file size that Quillsort accepts?

~~~
# Quillsort

Quillsort puts bibliography files into a consistent order and removes duplicate entries. It reads BibTeX, RIS and plain CSV and always writes the format that it read.

## Why another sorter
Most reference managers sort entries when they display them but leave the file as it is. That makes version control noisy, because two people who edit the same library produce different files. Quillsort writes the same output for the same set of entries, whatever order they came in.

## Usage
Run `quillsort library.bib` to sort a file in place, or add `--check` to report problems without changing anything. Exit code 1 means that the file was not sorted. This makes the check easy to use before a commit.
- `--by author` sorts by the first author and then by year.
- `--by key` sorts by citation key.
- `--keep-duplicates` turns off the removal of duplicates.

## Limits
Files of up to 640 MB are accepted. Larger files are refused with a message, because the program holds all entries in memory. Two entries count as duplicates when they share a DOI, or when title, year and first author agree after accents and capital letters are ignored.
Comments between entries are kept and travel with the entry that follows them. Comments at the end of the file stay there.

## Development
The code has no dependencies outside the standard library. Tests are in the `tests` folder and run in a few seconds. Please open an issue before you start on a new input format, since each one adds a parser that has to be looked after for years.
~~~

## D04

Question: How long is the Hollin Ridge loop?

~~~
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Hollin Ridge Trail Guide</title>
</head>
<body>
<main>
<h1>Hollin Ridge Trail Guide</h1>
<p>The Hollin Ridge trail follows an old shepherds' path along the edge of the plateau. It is open all year, although the upper part can be icy from December to March.</p>
<h2>The route</h2>
<p>The loop is 14.2 km long and starts at the stone barn beside the river. It climbs through beech forest, crosses two wooden bridges and reaches the ridge after about an hour. From there the view opens to the south. On clear days you can see the lighthouse.</p>
<p>Most walkers need five hours with breaks. The way down is steep for a short stretch below the ridge hut, and the chain there should be used when the rock is wet.</p>
<h2>What to bring</h2>
<ul>
<li>Water, since the spring at the hut is often dry in August.</li>
<li>A jacket, because the wind on the ridge is stronger than it looks from the valley.</li>
<li>A paper map, as phones lose their signal behind the quarry.</li>
</ul>
<h2>Dogs and livestock</h2>
<p>Dogs are welcome on a lead. Sheep graze on the plateau from May to October, and the gates must be closed behind you. Please do not feed the animals. Walkers who meet the herding dogs should stand still and let them pass.</p>
<h2>Ridge hut</h2>
<p>The hut is run by the hiking club and serves soup, bread and tea at weekends. It has twelve beds, which can be booked by telephone. Payment is in cash only. In winter the kitchen is closed, but a small room with a stove stays open as a shelter.</p>
</main>
</body>
</html>
~~~

## D05

Question: How often does Mosskeeper take a backup by default?

~~~
# Mosskeeper

Mosskeeper is a small backup tool for people who keep notes, photographs and letters on one home computer. It copies changed files to an external disk and keeps older versions so that mistakes can be undone.

## How it works
The program watches a list of folders. By default it takes a backup every 36 hours, provided that the disk is connected. If the disk is missing, Mosskeeper waits and starts as soon as it appears. Nothing is sent over the network.
Files are stored under their own names in dated folders. You can open a backup with any file manager, even on a computer where Mosskeeper is not installed.

## Setup
- Connect the disk and run `mosskeeper setup`.
- Choose the folders that you want to protect.
- Leave the program running in the background.
The first backup can take several hours. Later ones usually finish within minutes, because only files with a new size or date are copied. A summary is shown after each run.

## Restoring files
Run `mosskeeper restore` and pick a date. Files are copied back next to the current ones and never replace them, so you can compare both before you decide which to keep.

## Known problems
Files that are open in another program may be skipped. They are listed in the summary and tried again at the next run. Disks formatted for very old systems cannot hold files above 4 GB. Mosskeeper warns you about this during setup and suggests a different format.
~~~

## D06

Question: How much does the beginners' course at Fennick cost?

~~~
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Fennick Pottery Workshop</title>
</head>
<body>
<main>
<h1>Fennick Pottery Workshop</h1>
<p>Fennick Pottery is a shared workshop in a former dairy. Eight potters work here all year round, and three of them teach courses for people who have never touched clay before.</p>
<h2>Beginners' course</h2>
<p>The course runs over six evenings and costs 185 euros. Clay, glazes and two firings are included. Groups have at most nine people, so that everyone has a wheel. You will make a bowl, a mug and one piece of your own design.</p>
<p>No experience is needed. Wear clothes that may get dirty and keep your fingernails short. Long hair should be tied back near the wheels.</p>
<h2>Open studio</h2>
<p>People who have finished a course can rent a place by the month. Members have their own shelf and may use the kilns twice a week. The studio is quiet in the mornings and lively after work.</p>
<ul>
<li>Wheels are free for four hours at a time.</li>
<li>Tools stay in the workshop.</li>
<li>Everyone helps to clean the floor on the last Sunday of the month.</li>
</ul>
<h2>Firing service</h2>
<p>We also fire work made elsewhere. Please tell us which clay and glaze you used, since the wrong temperature can damage both the piece and the kiln shelves. Work is usually ready after ten days.</p>
<h2>Shop</h2>
<p>The small shop at the entrance sells pieces by all eight potters. Each piece carries the mark of its maker. Chipped pieces are sold at half price from a basket by the door, and the money goes towards new wheels.</p>
</main>
</body>
</html>
~~~

## D07

Question: Which version of Parsnip Queue removed support for XML?

~~~
# Parsnip Queue

Parsnip Queue passes jobs between programs on the same machine. It stores them in a single file, so there is no server to install and nothing to configure before the first job.

## Example
One program adds jobs with `parsnip put` and another takes them with `parsnip take`. A job that was taken but not confirmed within ten minutes goes back into the queue. This protects against programs that stop halfway.

## Job formats
Jobs can be plain text or JSON. Support for XML was removed in version 5.3, because the parser caused most of our security reports. Old XML jobs can be changed to JSON with the script in the `tools` folder.

## Ordering
Jobs are taken in the order in which they were added. A job with a priority jumps ahead of all jobs without one. Two jobs with the same priority keep their order.
- Priorities go from 1 to 9.
- Delayed jobs stay hidden until their time has come.
- Failed jobs are moved to a separate list after five attempts.

## When not to use it
The queue file must be on a local disk. Network drives do not lock files reliably, and jobs may then be taken twice. If several machines have to share the work, use a proper message broker.

## Support
Questions can be asked in the discussion area. Please search the older threads first, as most questions about locking have been answered there. Security problems should be reported by email and not in public.
~~~

## D08

Question: How many garden plots does the Ostrava Street site have?

~~~
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Ostrava Street Allotments</title>
</head>
<body>
<main>
<h1>Ostrava Street Allotments</h1>
<p>The Ostrava Street allotments lie between the railway line and the canal. Families, students and retired neighbours grow vegetables, berries and flowers here, and many of them have done so for decades.</p>
<h2>The site</h2>
<p>The site has 57 plots of different sizes. Water comes from four hand pumps, which are turned off during the first frost. A shared shed holds wheelbarrows, ladders and two lawnmowers. The key hangs in the glass box at the gate.</p>
<h2>Getting a plot</h2>
<p>There is a waiting list, and the wait is currently about two years. Write to the committee with your name, your address and the size you would like. Plots cannot be passed on to friends or sold. When a plot becomes free, the next person on the list has two weeks to decide.</p>
<ul>
<li>Small plots suit people who are new to gardening.</li>
<li>Large plots can be shared by two households.</li>
<li>Raised beds near the gate are kept for people who use a wheelchair.</li>
</ul>
<h2>Rules</h2>
<p>Fires are not allowed between April and October. Hedges may not grow higher than a person's shoulder. Weedkillers are forbidden because of the bees. Everyone joins two work days a year, when paths are repaired and the ditch is cleared.</p>
<h2>Bees</h2>
<p>Three hives stand at the far end of the site. The beekeeper sells honey at the gate in September. Please walk slowly near the hives and do not block the entrance holes. Anyone who is allergic should tell the committee.</p>
</main>
</body>
</html>
~~~

## D09

Question: Under which licence is Glasswing released?

~~~
# Glasswing Converter

Glasswing turns scanned recipe cards into plain text that can be searched. It was made for family collections, where handwriting, stains and folded corners are normal.

## What it does
The program finds the edges of each card, straightens the picture and reads the text line by line. Ingredients and steps are written into separate sections. Words it is not sure about are marked with a question mark so that a person can check them.

## Usage
- Put the scans into one folder, one card per file.
- Run `glasswing read cards/` and wait for the summary.
- Open `cards.txt` and look for question marks.
Scans should have at least 200 dots per inch. Photographs taken with a phone also work if the light is even. Cards written in pencil are difficult and often need a second scan with more contrast.

## Languages
English, Danish and Dutch are supported. Others can be added with a word list, which helps the program to choose between similar letters. Instructions are in the `languages` folder.

## Licence
Glasswing is released under the Zlib licence. The sample cards in the repository were donated by their owners and may be used for testing only.

## Plans
We would like to recognise drawings and keep them as small pictures beside the text. Help with this is welcome. Please talk to us before you start, since an earlier attempt is sitting in a branch and may save you some work.
~~~

## D10

Question: At what time does the last ferry leave Brindle?

~~~
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Brindle Ferry Timetable</title>
</head>
<body>
<main>
<h1>Brindle Ferry Timetable</h1>
<p>The Brindle ferry connects the village with the island of Sorn. The crossing takes twenty-five minutes in calm weather. The boat carries foot passengers, bicycles and up to sixteen cars.</p>
<h2>Timetable</h2>
<p>The first ferry leaves at six in the morning. After that there is a boat every ninety minutes. The last ferry leaves Brindle at 21:40 and stays on the island overnight. On public holidays the early boat does not run.</p>
<h2>Tickets</h2>
<p>Tickets are sold on board and at the kiosk by the pier. Children under six travel free. Islanders with a resident card pay half. Cars should be at the pier fifteen minutes before departure, and drivers stay with their vehicles until they are waved on.</p>
<ul>
<li>Dogs travel free but must stay on the lower deck.</li>
<li>Bicycles are tied to the rail at the front.</li>
<li>Large groups should call a day ahead.</li>
</ul>
<h2>Weather</h2>
<p>In strong wind the ferry may be cancelled at short notice. A red flag on the pier means that no boat will leave for at least two hours. Current information is read out on local radio after the news.</p>
<h2>On the island</h2>
<p>A bus waits for most boats and goes around the island once. The shop near the landing opens at nine. There is one cash machine, and it is sometimes empty at the end of a long weekend. Visitors who want to stay overnight should book early, as the two guest houses are small.</p>
</main>
</body>
</html>
~~~

## D11

Question: How many days does Copperleaf keep log files?

~~~
# Copperleaf Logger

Copperleaf writes log messages from small scripts to a file and keeps that file from growing without end. It is meant for home servers and hobby projects, where nobody reads the logs until something breaks.

## Quick start
Import the package and call `log("message")`. The first call creates a folder named `logs` beside your script. Each day gets its own file, and the file name contains the date.

## Retention
Log files are kept for 45 days and then deleted. Files that you rename are left alone, so you can keep an interesting day by giving it another name. The total size is shown when a script starts.

## Levels
- `note` is for ordinary messages.
- `warn` is for things that may need attention.
- `fail` also prints the message on the screen.
There are no other levels, and we do not plan to add any. In our experience people spend more time choosing between five levels than reading the results.

## Searching
Run `copperleaf find text` to search all files at once. Results are sorted by time and show two lines before and after each match. Compressed files are searched too, although this takes longer.

## Questions
Copperleaf can be used from several scripts at once, as each message is written in one step. It is not suited to programs that write thousands of messages per second. Time stamps use the clock of the machine. If the clock is wrong, the order of the messages will be wrong as well.
~~~

## D12

Question: Who founded the Saltmarsh observatory?

~~~
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Saltmarsh Bird Observatory</title>
</head>
<body>
<main>
<h1>Saltmarsh Bird Observatory</h1>
<p>The Saltmarsh Bird Observatory has counted migrating birds on this stretch of coast for more than sixty years. Its records are used by researchers in nine countries.</p>
<h2>History</h2>
<p>The observatory was founded by Ingrid Halloway, a school teacher who began counting geese from her kitchen window. Her first notebooks are on display in the entrance hall. The present building was finished after a storm had destroyed the wooden hut.</p>
<h2>Visiting</h2>
<p>Visitors are welcome from March to November. The hide by the lagoon seats twenty people and has windows at two heights, so that children can see out as well. Binoculars can be borrowed at the desk in exchange for an identity card.</p>
<ul>
<li>Guided walks start at eight in the morning.</li>
<li>Strong shoes are needed after rain.</li>
<li>Please switch off the sound of your phone.</li>
</ul>
<h2>Ringing</h2>
<p>Small birds are caught in fine nets, measured, given a light metal ring and released within minutes. Only trained staff may handle them. Visitors can watch on most mornings in September, when the numbers are highest. Nets stay closed in rain and strong wind.</p>
<h2>Supporting us</h2>
<p>The observatory lives on donations and on the work of volunteers. Helpers stay for at least two weeks and sleep in simple rooms above the office. They count birds, cook for each other and repair fences. Experience is useful but not required, since newcomers are always paired with someone who knows the site.</p>
</main>
</body>
</html>
~~~

## D13

Question: Which command builds the tile set in Otterlane?

~~~
# Otterlane Maps

Otterlane draws simple maps of footpaths for village websites. You give it a list of points and names, and it produces pictures that load quickly on old phones.

## Requirements
You need Node 20 or newer. No account and no key are required, because all the data comes from your own files. A map of a small parish takes less than a minute to draw.

## Building a map
Put your paths into `paths.json` and your labels into `labels.json`. Then run `otterlane weave` to build the tile set. The result is a folder of pictures together with a page that shows them. Copy the folder to your web server and you are done.
- Paths can have one of six colours.
- Labels are moved automatically when they overlap.
- Benches, gates and bridges have their own symbols.

## Checking your data
Points that lie far away from all others are reported, since they are usually typing mistakes. Two paths that almost touch are joined when the gap is shorter than three metres. This can be switched off in the settings.

## Printing
The same data can be turned into a PDF for notice boards. Text is larger in the printed version, and colours are replaced by dashed and dotted lines so that it can be copied in black and white.

## Help
The `examples` folder holds four complete maps. Most people start by changing one of them. If a path is missing from the result, look at the report first. It lists everything that was left out and explains why.
~~~

## D14

Question: Where does the Winterbourne choir rehearse?

~~~
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Winterbourne Choir</title>
</head>
<body>
<main>
<h1>Winterbourne Choir</h1>
<p>The Winterbourne choir is an amateur choir of about forty singers. We perform three concerts a year and sing at weddings, markets and sometimes on trains.</p>
<h2>Rehearsals</h2>
<p>We rehearse every Tuesday evening in the Granary Hall. The doors open at half past six and we begin with breathing exercises at seven. Halfway through there is a break with tea. Parking is difficult, so most of us walk or share a car.</p>
<h2>Joining</h2>
<p>You do not have to read music. New singers are invited to three rehearsals before they decide. After that the conductor listens to each new voice for a few minutes, only to find the right section. Nobody has ever been sent home.</p>
<ul>
<li>Sopranos and altos sit on the left.</li>
<li>Tenors are always in demand.</li>
<li>Basses bring the biscuits.</li>
</ul>
<h2>Repertoire</h2>
<p>We sing folk songs from several countries, some older church music and one new piece each year. The new piece is written for us by a young composer, who comes to the last rehearsals. Recordings of single parts are sent to all members so that they can practise at home.</p>
<h2>Concerts</h2>
<p>The summer concert takes place outdoors if the weather allows it. Entry is free, and we collect donations for the local hospice. The winter concert is usually full, so please come early. Children are welcome at both, and nobody minds if they move around a little.</p>
</main>
</body>
</html>
~~~

## D15

Question: How many devices can Burrow keep in step at once?

~~~
# Burrow Sync

Burrow keeps a folder in step across your own devices without a central server. Devices find each other on the local network and exchange changes directly.

## Concepts
Every device holds a complete copy. When a file changes, the new version is offered to all devices that are switched on. Devices that were off receive it later from any of the others. Up to 23 devices can take part at once.

## First steps
- Install Burrow on two devices.
- Run `burrow pair` on both and compare the four words on the screen.
- Choose the folder you want to keep in step.
The words protect you from pairing with a stranger's device on a shared network. If they differ, stop and try again.

## Conflicts
When the same file was changed on two devices, both versions are kept. The older one receives the name of its device as an ending. Burrow never mixes the contents of two files, because the result is rarely what anyone wanted.

## Deleting
Deleted files go into a hidden folder and stay there for a month. You can bring them back with `burrow undo`. Deleting on one device deletes on all, which surprises some people. The setting `one-way` turns this off for devices that serve only as a backup.

## Limits
Burrow does not work over the internet. People who need that usually combine it with a private network tool. Very large files are sent in pieces, and a broken transfer continues where it stopped.
~~~

## D16

Question: At what temperature does Elmstead bake its rye bread?

~~~
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Elmstead Cooking School</title>
</head>
<body>
<main>
<h1>Elmstead Cooking School</h1>
<p>The Elmstead Cooking School teaches everyday cooking in a large farmhouse kitchen. Classes are small, the tables are long and everyone eats together at the end.</p>
<h2>Our rye bread</h2>
<p>The bread we are asked about most is a dark rye loaf with caraway. The dough rests overnight in a cool room. We bake it at 215 degrees for about an hour, until the bottom sounds hollow. It should cool for half a day before it is cut, although hardly anyone waits that long.</p>
<p>The starter in our kitchen is older than the school. Students may take a spoonful home in a jar. Feed it once a week with flour and water, and keep it in the door of the refrigerator.</p>
<h2>Classes</h2>
<ul>
<li>Basic class: knives, stocks, eggs and simple sauces.</li>
<li>Bread class: three kinds of dough in one day.</li>
<li>Family class: adults and children cook lunch together.</li>
</ul>
<h2>Practical matters</h2>
<p>Aprons and knives are provided. Please tell us about allergies when you book, not on the day, since we buy the ingredients two days ahead. Classes can be moved free of charge up to one week before they start.</p>
<h2>Finding us</h2>
<p>The farmhouse is at the end of a gravel road behind the cider press. The last bus back to town leaves at ten in the evening. In winter we can arrange a shared taxi for people who stay to help with the dishes.</p>
</main>
</body>
</html>
~~~

## D17

Question: What is the default session timeout in Nettle Forms?

~~~
# Nettle Forms

Nettle Forms adds simple questionnaires to a static website. It stores the answers in a local database and sends nothing to outside services.

## Overview
A form is described in a short text file. Nettle reads it and produces the page, the checks and the table for the answers. Changing the text file changes all three, so they cannot drift apart.

## Settings
The file `nettle.toml` holds the settings. The default session timeout is 35 minutes. After that a half-finished form is discarded and the visitor has to start again. Visitors see a warning shortly before this happens.
- `title` is shown at the top of every page.
- `language` selects the texts of buttons and messages.
- `notify` is the address that receives a daily summary.

## Question types
There are short answers, long answers, single choice, multiple choice and dates. Questions can depend on earlier answers. Chains of more than three such questions are possible but tend to confuse people.

## Exporting
Answers can be exported as CSV or as a spreadsheet. Dates are written in the form year, month, day. Free text is exported exactly as it was typed, including line breaks.

## Privacy
Nettle does not store network addresses. Answers can be deleted one by one or all at once. If you ask for personal data, explain on the first page why you need it and how long you will keep it. A sample text is included.
~~~

## D18

Question: How long is the guarantee on repairs at Harrowgate?

~~~
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Harrowgate Cycle Repair</title>
</head>
<body>
<main>
<h1>Harrowgate Cycle Repair</h1>
<p>Harrowgate Cycle Repair is a workshop for everyday bicycles. We do not sell racing machines. We keep old bicycles on the road, and we enjoy doing it.</p>
<h2>Repairs</h2>
<p>Most repairs are finished within two days. Small jobs, such as a flat tyre or a loose brake, are often done while you wait. All repairs carry a guarantee of 18 months, except for tyres and brake pads, which wear down with use.</p>
<p>We always call before we start if a repair will cost more than we first thought. Replaced parts are kept for a week in case you would like to see them.</p>
<h2>Used bicycles</h2>
<p>Every used bicycle in the shop has been taken apart, cleaned and put together again. Prices depend on the age of the frame and the quality of the gears. You are welcome to ride around the block before you decide.</p>
<ul>
<li>Children's bicycles can be exchanged for a larger size.</li>
<li>Lights and a bell are always included.</li>
<li>Locks are sold separately.</li>
</ul>
<h2>Self-help evenings</h2>
<p>On Thursday evenings the workshop is open to anyone who wants to learn. A mechanic is there to help, and tools are free to use. Spare parts are charged at cost. Please bring old clothes and some patience.</p>
<h2>Opening hours</h2>
<p>We open at nine and close at five, with a break for lunch. In January the workshop is closed for two weeks, while we repair our own bicycles and count the stock.</p>
</main>
</body>
</html>
~~~

## D19

Question: Which audio format does Pebblecast use for finished episodes?

~~~
# Pebblecast

Pebblecast is a command line tool for people who make a podcast with one microphone and little time. It cleans the recording, adds the opening music and writes the feed.

## Workflow
- Record an episode and save it in the `raw` folder.
- Write the title and a short description in a text file with the same name.
- Run `pebblecast make` to produce the episode and the feed.
Finished episodes are written in the Opus format, because it sounds good at small sizes. The original recording is never changed.

## Cleaning
Long pauses are shortened, quiet voices are raised and steady background noise is reduced. The strength of each step can be set between 0 and 10. We recommend starting low, since strong settings make voices sound thin.

## Chapters
Write a time and a title on separate lines in the description, and they become chapters. Listeners can then jump to the part they care about. Players that do not know chapters simply ignore them.

## Publishing
Pebblecast does not upload anything. Copy the `public` folder to your web space with any tool you like. The feed has a fixed address, so listeners do not have to subscribe again when you move from one provider to another.

## Trouble
If the music is louder than the voice, lower the value of `music_level`. If an episode is missing from the feed, check that its text file has a title. An empty title is the most common mistake.
~~~

## D20

Question: How many steps lead to the top of the Crannock lighthouse?

~~~
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Crannock Lighthouse Museum</title>
</head>
<body>
<main>
<h1>Crannock Lighthouse Museum</h1>
<p>The Crannock lighthouse guided ships past the reef for more than a century. Today the light is automatic, and the keeper's house is a museum.</p>
<h2>The tower</h2>
<p>A spiral staircase of 194 steps leads to the lamp room. There are two landings with benches. The climb is not suitable for people with heart problems, and children must be at least one metre tall. From the gallery you can see the reef at low tide.</p>
<p>The original lamp is still in place. It floats in a bath of mercury and can be turned with one finger, although a glass wall now keeps visitors at a distance.</p>
<h2>The museum</h2>
<p>The keeper's house shows how three families lived here at the same time. Letters, tools and a school desk tell of long winters. One room is given over to the lifeboat crew and the rescues they carried out.</p>
<ul>
<li>Audio guides are available in five languages.</li>
<li>The garden is open to everyone without a ticket.</li>
<li>Large bags can be left at the desk.</li>
</ul>
<h2>Opening times</h2>
<p>The museum is open daily from Easter to the end of October. The tower closes in strong wind and during thunderstorms. School groups can also visit in winter if they write to us in advance.</p>
<h2>Café</h2>
<p>The café in the old oil store serves soup and home-made cake. Sea fog can arrive quickly, so bring a warm jacket even in July. The path along the cliff is not lit after dark.</p>
</main>
</body>
</html>
~~~

## D21

Question: In which file does Hazel store its tasks?

~~~
# Hazel Tasks

Hazel is a to-do list for the terminal. It has few features on purpose. You can add a task, finish a task and see what is left for today.

## Commands
- `hazel add "water the plants"` adds a task.
- `hazel done 3` marks task number three as finished.
- `hazel today` shows everything that is due.
Numbers are given again every morning, so they stay small. A task that is not finished moves to the next day without comment. After two weeks Hazel asks whether you still want to keep it.

## Storage
All tasks are stored in a single file named `hazel.db` in your home folder. You can copy it to another computer to take your list with you. Two computers should not use the same file at the same time.

## Dates
Hazel understands words such as tomorrow, Friday and next month. Exact dates are written as day and month. Tasks without a date are shown at the end of the list, below a thin line.

## Repeating tasks
Add `--every week` or `--every month` to repeat a task. The next one is created only after you have finished the last, so they never pile up while you are on holiday.

## Philosophy
We often receive requests for tags, projects, colours and reminders. Good programs for all of these exist already. Hazel stays small so that it can be learned in five minutes and trusted for years.
~~~

## D22

Question: In which month does the Dunmarrow seed fair take place?

~~~
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Dunmarrow Seed Exchange</title>
</head>
<body>
<main>
<h1>Dunmarrow Seed Exchange</h1>
<p>The Dunmarrow Seed Exchange keeps old vegetable varieties alive by growing them and passing them on. We have no shop. Seeds are given away, and we ask only that you bring some back one day.</p>
<h2>The seed fair</h2>
<p>Our fair takes place every year in February in the sports hall. Gardeners bring envelopes with seeds, labelled with the name, the year and the place where they were grown. Everyone may take up to ten envelopes. Short talks are given on the small stage throughout the day.</p>
<h2>Varieties</h2>
<p>The collection holds about four hundred varieties. Beans and tomatoes are the largest groups. Some came to us from a single family that had grown them for generations. We write down these stories together with the growing notes.</p>
<ul>
<li>Peas and beans are the easiest seeds to save.</li>
<li>Pumpkins cross easily and need some care.</li>
<li>Carrots flower only in their second year.</li>
</ul>
<h2>Becoming a seed keeper</h2>
<p>Seed keepers look after one or two varieties and return fresh seed every three years. We provide instructions and a person to call when something goes wrong. A balcony is enough for many plants.</p>
<h2>Storage</h2>
<p>Keep seeds dry, dark and cool. A tin box in an unheated room works well. Most seeds last for about four years, while onions and parsnips should be sown in the following spring. Old seeds can be tested on a damp cloth before you give up on them.</p>
</main>
</body>
</html>
~~~

## D23

Question: How many attempts does Ferrymail make to deliver a message?

~~~
# Ferrymail

Ferrymail sends email from programs that may lose their connection at any time. Messages are first written to disk and then delivered when the network is available.

## Motivation
Scripts on boats, trains and remote stations often fail because the mail server cannot be reached at that moment. Ferrymail separates writing a message from sending it, so that the script can finish and the message can wait.

## Delivery
Ferrymail makes 11 attempts to deliver a message. The pause between attempts grows from one minute to several hours. If the last attempt fails, the message is moved to the `stranded` folder and a line is written to the log.
- `ferrymail status` shows the messages that are waiting.
- `ferrymail push` tries to send them at once.
- `ferrymail drop` removes a message from the queue.

## Security
Passwords are kept in the key store of the operating system and never in the settings file. Connections are always encrypted. Servers with an expired certificate are refused, and there is no option to change that.

## Attachments
Files of any type can be attached. They are copied when the message is written, so later changes to the original file have no effect. Large files slow down the whole queue on weak connections. Consider sending a link in such cases.

## Testing
Run `ferrymail rehearse` to write messages to a folder instead of sending them. This is the safest way to try out a new script before it is used with real addresses.
~~~

## D24

Question: How many visitors can join one observatory night in Sable Valley?

~~~
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Sable Valley Observatory Nights</title>
</head>
<body>
<main>
<h1>Sable Valley Observatory Nights</h1>
<p>The Sable Valley observatory opens its dome to the public on clear nights between September and April. Members of the astronomy club explain what can be seen and answer questions.</p>
<h2>The evening</h2>
<p>We meet at the lower gate and walk up together without torches, so that our eyes can get used to the dark. At most 26 visitors can take part in one night, as the dome is small. The programme lasts about two hours.</p>
<p>Depending on the season you will see the moon, planets, star clusters and perhaps a distant galaxy. Galaxies look like pale smudges, even in a large telescope. Many visitors find the craters of the moon far more impressive.</p>
<h2>Booking</h2>
<ul>
<li>Places can be booked four weeks ahead.</li>
<li>We decide at five in the afternoon whether the sky is clear enough.</li>
<li>If the evening is cancelled, your booking moves to the next date.</li>
</ul>
<h2>What to wear</h2>
<p>The dome is not heated, because warm air would blur the picture. Wear a hat, gloves and thick socks, even in autumn. Hot drinks are available in the small room below the dome. Please do not bring lamps or use the flash on your phone.</p>
<h2>The telescope</h2>
<p>The main telescope was built by club members over six winters. They ground the mirror by hand in a cellar. It stands on a concrete pillar that does not touch the floor, so footsteps do not shake the image.</p>
</main>
</body>
</html>
~~~
