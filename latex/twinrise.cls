% TwinRISE documents in LaTeX, same layout as the Word templates.
% Options: note (default; short documents: policies, charters, notes)
% or deliverable (cover page, Disclaimer page, chapters on new pages).
% Needs LuaLaTeX or XeLaTeX, twinrise-brand.sty (generated), the
% Schibsted Grotesk static files, twinrise_logo-light.pdf,
% twinrise_logo-dark.pdf and eu_funded-pos.pdf next to the document or
% in the TeX search path.
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{twinrise}[2026/12/22 TwinRISE documents]

\newif\iftr@deliverable
\DeclareOption{deliverable}{\tr@deliverabletrue}
\DeclareOption{note}{\tr@deliverablefalse}
\DeclareOption*{\PassOptionsToClass{\CurrentOption}{article}}
\ProcessOptions\relax
\LoadClass[11pt,a4paper]{article}

\RequirePackage{iftex}
\RequirePackage{etoolbox}
\RequireTUTeX
\RequirePackage{twinrise-brand}
\RequirePackage[a4paper,margin=22mm,headsep=6mm,footskip=12mm,
  includeheadfoot=false]{geometry}
\RequirePackage{fontspec}
\RequirePackage{graphicx}
\RequirePackage{fancyhdr}
\RequirePackage{titlesec}
\RequirePackage{enumitem}
\RequirePackage{needspace}
\RequirePackage[font={color=tr-text-caption},labelfont=bf]{caption}
\RequirePackage{tikz}

% Set at \begin{document}: templates that load lmodern after the
% class (pandoc, Quarto) would otherwise reset the main font.
\newcommand\tr@fonts{%
  \setmainfont{SchibstedGrotesk}[
    Extension=.ttf, Scale=1,
    UprightFont=*-Regular, BoldFont=*-Bold,
    ItalicFont=*-Italic, BoldItalicFont=*-BoldItalic]%
  \setsansfont{SchibstedGrotesk}[
    Extension=.ttf, Scale=1,
    UprightFont=*-Regular, BoldFont=*-Bold,
    ItalicFont=*-Italic, BoldItalicFont=*-BoldItalic]%
  \normalfont}
\AtBeginDocument{\tr@fonts}
\linespread{1.15}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0.55em}
\AtBeginDocument{\color{tr-text-body}}
\AtBeginDocument{\@ifpackageloaded{url}{\urlstyle{same}}{}}
% One space after a full stop, as in the Word templates.
\frenchspacing

% Font size of a text element of project.yml, in pt.
\newcommand\tr@size[1]{%
  \fontsize{\csname tr@pt@#1\endcsname}%
    {\fpeval{1.2*\csname tr@pt@#1\endcsname}}\selectfont}

% Document data
% \def, not \newcommand: \ifx against \@empty needs short macros.
\def\tr@kicker{}
\def\tr@version{}
\def\tr@deliverable{}
\newcommand\kicker[1]{\def\tr@kicker{#1}}
\newcommand\version[1]{\def\tr@version{#1}}
\newcommand\deliverable[1]{\def\tr@deliverable{#1}}

% Header: logo left, document label right. Footer, one line: EU
% emblem, grant number, page number (MGA Art. 17.2; the disclaimer of
% Art. 17.3 is written once, see below).
% Label: deliverable, title and the version up to its first comma.
\def\tr@first#1,#2\@nil{#1}
\newcommand\tr@label{%
  \ifx\tr@deliverable\@empty\else\tr@deliverable\ -- \fi
  \@title\ifx\tr@version\@empty\else\ \textperiodcentered\
  \expandafter\tr@first\tr@version,\@nil\fi}
\fancypagestyle{twinrise}{%
  \fancyhf{}%
  \renewcommand\headrulewidth{0pt}%
  \renewcommand\footrulewidth{0pt}%
  \fancyhead[L]{\includegraphics[width=35.7mm]{twinrise_logo-light.pdf}}%
  \fancyhead[R]{\color{tr-text-footer}\tr@size{footer}\tr@label}%
  \fancyfoot[L]{\raisebox{-2mm}{%
    \includegraphics[height=6.9mm]{eu_funded-pos.pdf}}}%
  \fancyfoot[C]{\color{tr-text-footer}\tr@size{footer}\TRgrant}%
  \fancyfoot[R]{\color{tr-text-footer}\tr@size{footer}\thepage}}
\setlength{\headheight}{8mm}
\pagestyle{twinrise}

% Headings: 1. indigo with a rule, 1.1 sunrise, 1.1.1 indigo.
\titleformat{\section}
  {\color{tr-text-heading-1}\tr@size{heading-1}\bfseries}
  {\thesection.}{0.8em}{}
  [{\color{tr-graphics-rule}\titlerule[0.75pt]}]
\titleformat{\subsection}
  {\color{tr-text-heading-2}\tr@size{heading-2}\bfseries}
  {\thesubsection}{0.8em}{}
\titleformat{\subsubsection}
  {\color{tr-text-heading-3}\tr@size{heading-3}\bfseries}
  {\thesubsubsection}{0.8em}{}
\titlespacing*{\section}{0pt}{12pt}{10pt}
\titlespacing*{\subsection}{0pt}{14pt}{6pt}
\titlespacing*{\subsubsection}{0pt}{10pt}{4pt}
\iftr@deliverable
  \pretocmd{\section}{\clearpage}{}{}
\fi
% A heading needs room for a few lines after it, or it moves to the
% next page: a lead-in glued to its list leaves no break point after it.
\pretocmd{\section}{\Needspace{8\baselineskip}}{}{}
\pretocmd{\subsection}{\Needspace{5\baselineskip}}{}{}

% A lead-in stays on the page of the list it introduces.
\setlist{beginpenalty=10000}
\setlist[itemize]{label={\color{tr-text-body}\textbullet}}
\setlist[enumerate]{label={\color{tr-text-list-number}\bfseries
  \arabic*.}}
\AtBeginDocument{\@ifpackageloaded{hyperref}{%
  \hypersetup{colorlinks=true,allcolors=tr-text-body}}{}}

% Boxed statement: cream ground, sunrise bar on the left.
\newenvironment{trbox}
  {\par\medskip\noindent\begin{tikzpicture}\node[
     fill=tr-cream, inner xsep=4mm, inner ysep=3mm,
     text width=\linewidth-8mm-1.5mm, align=left,
     path picture={\fill[tr-graphics-box-bar]
       (path picture bounding box.south west) rectangle
       ([xshift=1.5mm]path picture bounding box.north west);}
   ] \bgroup\color{tr-text-box}}
  {\egroup;\end{tikzpicture}\par\medskip}

\newcommand\tr@disclaimer{%
  \par\vspace{2em}{\color{tr-graphics-rule}\hrule height 0.4pt}
  \vspace{0.6em}{\color{tr-text-disclaimer}\tr@size{disclaimer}%
  \TRdisclaimer\par}}

\iftr@deliverable
  % Cover: indigo ground, white logo, white title, light orange
  % kicker; then the Disclaimer page.
  \renewcommand\maketitle{%
    \begin{titlepage}
    \begin{tikzpicture}[remember picture,overlay]
      \fill[tr-indigo] (current page.south west)
        rectangle (current page.north east);
      \node[anchor=north west] at ([xshift=22mm,yshift=-22mm]
        current page.north west)
        {\includegraphics[width=70mm]{twinrise_logo-dark.pdf}};
      \node[anchor=south west, text width=166mm, align=left] at
        ([xshift=22mm,yshift=60mm]current page.south west) {%
        {\color{tr-text-cover-kicker}\tr@size{cover-kicker}\bfseries
          \MakeUppercase{\ifx\tr@deliverable\@empty\tr@kicker\else
          Deliverable \tr@deliverable\fi}\par}\vspace{4mm}
        {\color{tr-text-cover-title}\tr@size{cover-title}\bfseries
          \@title\par}\vspace{6mm}
        {\color{tr-text-cover-title}\@author\par
         \ifx\tr@version\@empty\else\tr@version\par\fi\@date\par}};
    \end{tikzpicture}
    \end{titlepage}
    \section*{Disclaimer}
    {\color{tr-text-body}\TRdisclaimer\par}
    \clearpage}
\else
  \renewcommand\maketitle{%
    {\color{tr-text-kicker}\tr@size{kicker}\bfseries
      \addfontfeature{LetterSpace=4}\MakeUppercase{\tr@kicker}\par}
    \vspace{2mm}
    {\color{tr-text-title}\tr@size{title}\bfseries
      \@title\par}
    \vspace{3mm}
    {\color{tr-text-subtitle}\tr@size{subtitle}%
      \ifx\tr@version\@empty\@date\else\tr@version\fi\par}
    \vspace{8mm}}
  \AtEndDocument{\tr@disclaimer}
\fi
\endinput
