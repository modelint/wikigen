## Class Model Description Wiki Generator

Here we take the *.xcm files (Executable Class Models) of a single modeled domain as input and output a set of class and relationship description markdown files into a local Github wiki directory.

The descriptions come from the *.xcm files, along with the identifiers, attribute types, relationship phrases and formalization. Images referenced in the descriptions are copied into the wiki. So the model files are the single source for the wiki pages. A placeholder is inserted wherever a description is missing.

The domain and subsystem descriptions come from the optional `domain.md` and `subsystem.md` files. Their text is copied as is, so you can use any markdown supported by the wiki.

To include an image in any description, put its file name in angle brackets on a line by itself, `<R152-10.png>` for example. The file goes in the `images` folder next to the file that refers to it. All images are copied into a single `images` folder in the wiki, so each one needs a different name. You'll get a warning if an image is missing or two have the same name.

Start with a domain folder that contains a folder for each subsystem. Each subsystem has one class-model folder with one *.xcm file:

    vehicle-guidance/
        domain.md           description of the domain (optional)
        images/             images referenced in domain.md (optional)
        ego/
            subsystem.md    description of the subsystem (optional)
            images/         images referenced in subsystem.md (optional)
            class-model/
                ego.xcm
                images/     images referenced in descriptions, <R152-10.png> for example
        road/
            subsystem.md
            class-model/
                road.xcm

Then do this:

`% wikigen -d vehicle-guidance -w driving.wiki`

`-d` specifies the path to your domain folder

`-w` specifies the target wiki directory, it will be created if it does not exist

`-u` (optional) specifies the web location of the domain folder, https://github.com/me/driving/blob/main/vehicle-guidance for example. If supplied, each subsystem page shows its class diagram, with links to a pdf of the diagram and the model text.

The diagram files can be anywhere in the subsystem folder, but the convention is a `layouts` folder inside `class-model`. For `road.xcm`, the page shows `road_xuml.svg` and links to `road_xuml.pdf`, or to `road.pdf` if there isn't one. The files are not copied into the wiki, so they must be pushed to the web location. You can generate them with [Flatland](https://github.com/modelint/flatland).

### What gets generated

For each subsystem you get a page that links to a page for each class and relationship. These pages are overwritten each time you run the command, so edit descriptions in the xcm and `subsystem.md` files and not in the wiki.

You also get an "About this domain" page. If there is a `domain.md` file, the page is overwritten with its text each time. Otherwise a placeholder page is created, which is yours to edit and is never overwritten.

If there isn't one already, you also get a sidebar with a section for the domain. It is yours to edit and rearrange, and is never overwritten. If you add a subsystem later, wikigen will tell you what link to add to your sidebar.

Any other files in the wiki, such as Home.md, are left alone.

There are some debug options, version etc.

Type:

`% wikigen -help`

To get the most up to date list of options

### Installation

I recommend creating a virtual environment with python 3.13

(download python 3.13 and ensure that this is the current version)

% python3 venv wiki_env

Activate the environment

`% source wiki_env/bin/activate`

Then with that environment activated (as indicated by the parenthesis before the shell prompt below):

`(wikigen) % pip install xcm-wiki-gen`

Now you've got the package installed in your environment.
At this point you can deactivate your environment if you like:

`(wikigen) % deactivate`

`% `

Later you can always reactivate the environment and upgrade to the latest version with:

`% source wiki_env/bin/activate`

`(wikigen) % pip install xcm-wiki-gen -U`

The binary command is in wiki_env/bin directory. To elminate the need to go back and keep activating the environment, just create a symbolic link to the command whereever you keep your local bin files. I do this:

`% cd ~/bin`

`% ln -s wiki_env/bin/wikigen .`

Now open a new terminal window (or refresh your shell environment) and the command should be available. A quick test is just to check the version.

`% wikigen -V`

`Blueprint Class Model Wiki Generator version: 0.1.2`

`%`


