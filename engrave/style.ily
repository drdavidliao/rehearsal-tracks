%% The look of an engraved replica (engrave.py puts the song's numbers in place of the words between at-signs). Lengths are PDF points unless said.
%% Music glyphs come from Finale Maestro (SMuFL), with their true ink boxes, so LilyPond spaces and collides the shapes that print.

#(set-global-staff-size (* 4 @SS@ (/ 72.27 72)))
#(define SS @SS@)
#(define (bps x) (/ x SS))                                       % points -> staff spaces
#(define glyphs (make-hash-table))                              % name -> (character x0 x1 y0 y1 advance), in spaces
#(for-each (lambda (g) (hash-set! glyphs (car g) (cdr g))) '(@GLYPHS@))
#(define note-table (make-hash-table))                          % moment -> x of the notes' left edge, in spaces from the margin
#(define bar-table (make-hash-table))                           % moment -> x of the barline's middle
#(for-each (lambda (p) (hash-set! note-table (car p) (cdr p))) '(@NOTES@))
#(for-each (lambda (p) (hash-set! bar-table (car p) (cdr p))) '(@BARS@))
#(define page-texts '())                                       % page -> markup, filled in after this file
#(define tracing @TRACE@)                                       % each movable object carries a link with its name (fit.py reads them)

#(define-markup-command (bpsize layout props size arg) (number? markup?)
   (interpret-markup layout props (make-abs-fontsize-markup (* size (/ 72.27 72)) arg)))

%% ---- glyphs ----
#(define (glyph-stencil layout props name scale)
   (let* ((g (or (hash-ref glyphs name) (begin (ly:warning "no glyph ~a" name) (hash-ref glyphs "noteheadBlack"))))
          (st (interpret-markup layout props
                (make-override-markup '(font-name . "Finale Maestro") (make-abs-fontsize-markup (* 4 SS scale (/ 72.27 72)) (car g)))))
          (n (lambda (i) (* scale (list-ref g i)))))
     (ly:make-stencil (ly:stencil-expr st) (cons (n 1) (n 2)) (cons (n 3) (n 4)))))
#(define (advance name) (list-ref (hash-ref glyphs name) 5))
#(define-markup-command (smufl layout props name scale) (string? number?) (glyph-stencil layout props name scale))
#(define (gl grob name . scale)
   (glyph-stencil (ly:grob-layout grob) (ly:grob-alist-chain grob (ly:output-def-lookup (ly:grob-layout grob) 'text-font-defaults)) name (if (pair? scale) (car scale) 1)))
#(define (mag grob) (magstep (ly:grob-property grob 'font-size 0)))

#(define (g-head grob)
   (let ((l (ly:grob-property grob 'duration-log)) (s (ly:grob-property grob 'style 'default)))
     (gl grob (cond ((eq? s 'cross) (if (= l 1) "noteheadXHalf" "noteheadXBlack"))
                    ((< l 0) "noteheadDoubleWhole") ((= l 0) "noteheadWhole") ((= l 1) "noteheadHalf") (else "noteheadBlack")) (mag grob))))
#(define (g-attach grob)
   ;; where the stem meets the head: the font's own anchors, up stems on the right, down stems on the left
   (let* ((l (ly:grob-property grob 'duration-log)) (stem (ly:grob-object grob 'stem #f)) (d (if (ly:grob? stem) (ly:grob-property stem 'direction UP) UP))
          (y (cond ((eq? (ly:grob-property grob 'style 'default) 'cross) 0.9) ((= l 1) 0.36) (else 0.27))))
     (cons d (* d y))))
#(define (acc-name a) (cond ((= a 1/2) "accidentalSharp") ((= a -1/2) "accidentalFlat") ((= a 1) "accidentalDoubleSharp") ((= a -1) "accidentalDoubleFlat") (else "accidentalNatural")))
#(define (g-acc grob)
   (let ((st (gl grob (acc-name (ly:grob-property grob 'alteration)) (mag grob))))
     (if (eq? #t (ly:grob-property grob 'parenthesized))
         (let ((l (gl grob "accidentalParensLeft" (mag grob))) (r (gl grob "accidentalParensRight" (mag grob))))
           (ly:stencil-combine-at-edge (ly:stencil-combine-at-edge l X RIGHT st 0.05) X RIGHT r 0.05)) st)))
#(define (g-key grob)
   (let* ((c0 (modulo (ly:grob-property grob 'c0-position 0) 7)) (al (ly:grob-property grob 'alteration-alist '()))
          (down (cond ((= c0 1) 0) ((= c0 6) -2) (else 0)))      ; treble, bass
          (place '((1/2 . ((3 . 4) (0 . 1) (4 . 5) (1 . 2) (5 . -1) (2 . 3) (6 . 0))) (-1/2 . ((6 . 0) (2 . 3) (5 . -1) (1 . 2) (4 . -2) (0 . 1) (3 . -3)))))
          (alt (if (pair? al) (cdar al) 0)) (order (or (assv-ref place alt) '()))
          (steps (map (lambda (e) (if (pair? (car e)) (cdar e) (car e))) al)) (name (acc-name alt)))
     (let loop ((o order) (x 0) (acc empty-stencil))
       (cond ((null? o) acc)
             ((memv (caar o) steps) (loop (cdr o) (+ x (* @KEYSTEP@ (advance name))) (ly:stencil-add acc (ly:stencil-translate (gl grob name) (cons x (/ (+ down (cdar o)) 2))))))
             (else (loop (cdr o) x acc))))))
#(define (g-clef grob)
   (let ((n (ly:grob-property grob 'glyph-name "")) (m (ly:grob-property grob 'glyph "")))
     (let* ((change (string-suffix? "_change" n)) (oct (assoc-get 'oct (ly:grob-property grob 'details '()) 0)))
       (cond ((string-prefix? "clefs.G" n) (gl grob (if (eqv? oct -7) "gClef8vb" "gClef") (if change 0.75 1)))
             ((string-prefix? "clefs.F" n) (gl grob "fClef" (if change 0.75 1)))
             (else (ly:clef::print grob))))))
#(define (g-digits grob n)
   (let loop ((cs (string->list (number->string n))) (x 0) (acc empty-stencil))
     (if (null? cs) (cons acc x)
         (let ((nm (string-append "timeSig" (string (car cs)))))
           (loop (cdr cs) (+ x (advance nm)) (ly:stencil-add acc (ly:stencil-translate-axis (gl grob nm) x X)))))))
#(define (g-time grob)
   (let* ((fr (ly:grob-property grob 'time-signature '(4 . 4))) (sty (ly:grob-property grob 'style #f)))
     (if (and (eq? sty 'C) (member fr '((4 . 4) (2 . 2))))
         (gl grob (if (equal? fr '(4 . 4)) "timeSigCommon" "timeSigCutCommon"))
         (let* ((a (g-digits grob (car fr))) (b (g-digits grob (cdr fr))) (w (max (cdr a) (cdr b))) (mid (lambda (p) (/ (- w (cdr p)) 2))))
           (ly:stencil-add (ly:stencil-translate (car a) (cons (mid a) 1)) (ly:stencil-translate (car b) (cons (mid b) -1)))))))
#(define rest-names '((-1 . "restDoubleWhole") (0 . "restWhole") (1 . "restHalf") (2 . "restQuarter") (3 . "rest8th") (4 . "rest16th") (5 . "rest32nd")))
#(define (g-rest grob) (gl grob (or (assv-ref rest-names (ly:grob-property grob 'duration-log)) "rest8th") (mag grob)))
#(define (g-mmrest grob)
   (let* ((o (ly:multi-measure-rest::print grob)) (ox (ly:stencil-extent o X)) (oy (ly:stencil-extent o Y)) (g (gl grob "restWhole")))
     (if (interval-empty? ox) o
         (ly:stencil-translate g (cons (- (interval-center ox) (interval-center (ly:stencil-extent g X))) (- (cdr oy) (cdr (ly:stencil-extent g Y))))))))
#(define (g-flag grob)
   (let* ((stem (ly:grob-parent grob X)) (up (= UP (ly:grob-property stem 'direction UP))) (l (ly:grob-property stem 'duration-log 3)) (m (mag stem)))
     (let ((st (ly:stencil-translate-axis (gl grob (string-append "flag" (case l ((3) "8th") ((4) "16th") ((5) "32nd") (else "64th")) (if up "Up" "Down")) m) (- (/ (ly:staff-symbol-line-thickness grob) 2)) X)))
       (if (equal? "grace" (ly:grob-property grob 'stroke-style #f))
           (ly:stencil-add st (ly:stencil-scale (make-line-stencil 0.1 -0.5 (if up -2.0 2.0) 1.1 (if up -0.7 0.7)) (/ m 0.707) (/ m 0.707))) st))))
#(define (g-dots grob)
   (let loop ((i 0) (acc empty-stencil)) (if (>= i (ly:grob-property grob 'dot-count 1)) acc
     (loop (1+ i) (ly:stencil-add acc (ly:stencil-translate-axis (gl grob "augmentationDot" (mag grob)) (* i 0.7) X))))))
#(define (g-script grob)
   (let* ((ss (ly:grob-property grob 'script-stencil)) (n (if (pair? ss) (cdr ss) ss)) (up (= UP (ly:grob-property grob 'direction UP))) (s (if (pair? n) (if up (cdr n) (car n)) n))
          (nm (cond ((member s '("ustaccato" "dstaccato" "staccato")) "articStaccato") ((member s '("ufermata" "dfermata")) "fermata") ((equal? s "sforzato") "articAccent")
                    ((member s '("umarcato" "dmarcato")) "articMarcato") ((member s '("utenuto" "dtenuto" "tenuto")) "articTenuto") (else #f))))
     (if nm (let* ((g (gl grob (string-append nm (if up "Above" "Below")) (if (equal? nm "fermata") @FERMATA@ 1))) (e (ly:stencil-extent g X))) (ly:stencil-translate-axis g (- (interval-center e)) X)) (ly:script-interface::print grob))))
#(define (g-breath grob) (gl grob "breathMarkComma"))
#(define dyn-names '(("p" . "dynamicPiano") ("f" . "dynamicForte") ("m" . "dynamicMezzo") ("s" . "dynamicSforzando") ("z" . "dynamicZ") ("r" . "dynamicRinforzando")
                     ("mp" . "dynamicMP") ("mf" . "dynamicMF") ("pp" . "dynamicPP") ("ff" . "dynamicFF") ("ppp" . "dynamicPPP") ("fff" . "dynamicFFF") ("fp" . "dynamicFortePiano")
                     ("sfz" . "dynamicSforzato") ("sf" . "dynamicSforzando1") ("sffz" . "dynamicSforzatoFF") ("sfp" . "dynamicSforzandoPiano")))
#(define (g-dynamic grob)
   (let* ((t (markup->string (ly:grob-property grob 'text))) (n (assoc-ref dyn-names t)) (st (if n (gl grob n (* @DYNSCALE@ (assoc-get 'scale (ly:grob-property grob 'details '()) 1))) (ly:text-interface::print grob))) (e (ly:stencil-extent st X)))
     (ly:stencil-translate-axis st (- (car e)) X)))

%% ---- chord symbols: letters in the text font, signs from the music font, what stands between ^ and ^ smaller and higher ----
#(define-markup-command (chordname layout props size small rise acc acc-rise track paren sharp sharp-rise str) (number? number? number? number? number? number? number? number? number? string?)
   (let* ((small (if (string-index str #\() (* small paren) small)) (run (lambda (s up) (interpret-markup layout props (make-bpsize-markup (* size (if up small 1)) (make-simple-markup s))))))
     (let loop ((cs (string->list str)) (up #f) (x 0) (st empty-stencil))
       (if (null? cs) st
         (let* ((c (car cs)) (k (if up small 1)))
           (cond ((char=? c #\^) (loop (cdr cs) (not up) x st))
                 ((char=? c (integer->char #x2009)) (loop (cdr cs) up (+ x (bps (* size .15))) st))
                 ((char=? c (integer->char #x200A)) (loop (cdr cs) up (+ x (bps (* size .07))) st))
                 ((and (char=? c #\¦) (pair? (cdr cs)) (char=? (cadr cs) #\{))               ; two lines of figures, one over the other: ¦{upper/lower}
                  (let* ((s (list->string (cddr cs))) (m (string-index s #\/)) (e (string-index s #\})) (one (lambda (t) (loop (string->list t) #t 0 empty-stencil))) (a (one (substring s 0 m))) (b (one (substring s (1+ m) e))))
                    (loop (string->list (substring s (1+ e))) up (+ x (max (interval-length (ly:stencil-extent a X)) (interval-length (ly:stencil-extent b X))) (bps track))
                      (ly:stencil-add st (ly:stencil-translate a (cons x (bps (* size .22)))) (ly:stencil-translate b (cons x (bps (* size -.3))))))))
                 ((and (char=? c #\¦) (pair? (cdr cs)) (pair? (cddr cs)))
                  (let ((a (run (string (cadr cs)) #t)) (b (run (string (caddr cs)) #t)))
                    (loop (cdddr cs) up (+ x (max (interval-length (ly:stencil-extent a X)) (interval-length (ly:stencil-extent b X))) (bps track))
                      (ly:stencil-add st (ly:stencil-translate a (cons x (bps (* size .36)))) (ly:stencil-translate b (cons x (bps (* size -.22))))))))
                 ((memv c '(#\♭ #\♯)) (let ((g (glyph-stencil layout props (if (char=? c #\♭) "accidentalFlat" "accidentalSharp") (* (if (char=? c #\♭) acc sharp) k))))
                    (loop (cdr cs) up (+ x .06 (cdr (ly:stencil-extent g X)) .08) (ly:stencil-add st (ly:stencil-translate g (cons (+ x .06) (+ (if up rise 0) (* k (if (char=? c #\♭) acc-rise sharp-rise)))))))))
                 (else (let* ((g (run (string c) up)) (nx (if (pair? (cdr cs)) (cadr cs) #f))
                              (w (if (and nx (not (memv nx '(#\♭ #\♯ #\^)))) (- (interval-length (ly:stencil-extent (run (string c nx) up) X)) (interval-length (ly:stencil-extent (run (string nx) up) X))) (interval-length (ly:stencil-extent g X)))))
                    (loop (cdr cs) up (+ x w (bps track)) (ly:stencil-add st (ly:stencil-translate g (cons x (if up rise 0)))))))))))))

%% ---- tracing ----
#(define (traced f)
   (lambda (grob)
     (let ((st (f grob)) (id (assoc-get 'id (ly:grob-property grob 'details '()) #f)))
       (if (and tracing id (ly:stencil? st) (not (ly:stencil-empty? st)))
           (ly:stencil-add (ly:make-stencil (list 'url-link id (ly:stencil-extent st X) (ly:stencil-extent st Y))) st) st))))

%% ---- columns put where the page has them ----
#(define moved-systems '())
#(define (place-columns! sys)
   (if (and (ly:grob? sys) (not (memq sys moved-systems)))
       (let* ((cols (ly:grob-array->list (ly:grob-object sys 'columns))) (when-of (lambda (c) (ly:grob-property c 'when (ly:make-moment 0))))
              (musical? (lambda (c) (eq? (grob::name c) 'PaperColumn))) (at (lambda (c) (ly:grob-relative-coordinate c sys X)))
              (all (ly:grob-array->list (ly:grob-object sys 'all-elements)))
              (barlines (filter (lambda (g) (and (eq? (grob::name g) 'BarLine) (ly:stencil? (ly:grob-property g 'stencil)) (not (interval-empty? (ly:grob-extent g g X))))) all))
              (heads (filter (lambda (g) (and (eq? (grob::name g) 'NoteHead) (not (eq? #t (ly:grob-property g 'transparent #f))))) all))
              (bar-x (lambda (c) (let ((bs (filter (lambda (g) (eq? (ly:item-get-column g) c)) barlines)))
                                   (and (pair? bs) (apply max (map (lambda (g) (cdr (ly:grob-extent g sys X))) bs))))))
              (first-bar (and (pair? cols) (ly:moment-main (when-of (car cols)))))
              (anchors
               (filter identity (map (lambda (c)
                 (let* ((w (when-of c)) (m (ly:moment-main w)))
                   (if (musical? c)
                       (let ((x (hash-ref note-table m #f))) (and x (zero? (ly:moment-grace w)) (cons (at c) x)))
                       (let ((x (hash-ref bar-table m #f)) (b (and (not (eqv? (ly:item-break-dir c) RIGHT)) (bar-x c)))) (and x b (cons b x)))))) cols)))
              (anchors (sort anchors (lambda (a b) (< (car a) (car b)))))
              (where (lambda (x)
                (cond ((null? anchors) x)
                      ((<= x (caar anchors)) (+ x (- (cdar anchors) (caar anchors))))
                      (else (let loop ((l anchors))
                        (cond ((null? (cdr l)) (+ x (- (cdar l) (caar l))))
                              ((<= x (caadr l)) (let ((a (car l)) (b (cadr l))) (if (= (car a) (car b)) (cdr a) (+ (cdr a) (* (- x (car a)) (/ (- (cdr b) (cdr a)) (- (car b) (car a))))))))
                              (else (loop (cdr l)))))))))
              (moves (map (lambda (c)
                (let* ((w (when-of c)) (m (ly:moment-main w)) (g (ly:moment-grace w)) (x (at c)))
                  (cons c (cond
                    ((and (not (musical? c)) (eqv? (ly:item-break-dir c) RIGHT)) 0)                    ; clef, key, time at a line's start
                    ((not (musical? c)) (let ((b (bar-x c))) (if b (- (where b) b) (- (where x) x))))
                    ((zero? g) (- (where x) x))
                    ;; grace notes stay as far from their note as LilyPond set them
                    (else (let ((main (find (lambda (d) (and (musical? d) (equal? (ly:moment-main (when-of d)) m) (zero? (ly:moment-grace (when-of d))))) cols)))
                            (if main (- (where (at main)) (at main)) (- (where x) x)))))))) cols)))
         (set! moved-systems (cons sys moved-systems))
         (for-each (lambda (m) (ly:grob-translate-axis! (car m) (cdr m) X)) moves))))
#(define (columns-placed g) (place-columns! (ly:grob-system g)))

%% ---- words under notes: centred on the letters, punctuation hanging ----
#(define hang-chars (string->char-set ".,;:!?\"'()“”‘’…—–*"))
#(define (lyric-hang grob)
   (let* ((base (+ (ly:self-alignment-interface::aligned-on-x-parent grob) (assoc-get 'nudge (ly:grob-property grob 'details '()) 0))) (t (ly:grob-property grob 'text)))
     (if (or (not (string? t)) (not @HANG@)) base
         (let ((core (string-trim-both t hang-chars)))
           (if (or (string-null? core) (string=? core t)) base
               (let* ((i (string-contains t core)) (w (lambda (s) (if (string-null? s) 0 (interval-length (ly:stencil-extent (grob-interpret-markup grob s) X))))))
                 (+ base (/ (- (w (substring t (+ i (string-length core)))) (w (substring t 0 i))) 2))))))))

%% ---- bracket and brace, in points from the outer staff lines ----
#(define (span-of grob)
   (let* ((e (ly:grob-object grob 'elements)) (c (ly:grob-common-refpoint-of-array grob e Y)) (x (ly:relative-group-extent e c Y)) (me (ly:grob-relative-coordinate grob c Y)) (h (/ @STAFFLINE@ 2)))
     (cons (+ (- (car x) me) h) (- (cdr x) me h))))
#(define (no-span? sp) (or (not (finite? (car sp))) (not (finite? (cdr sp))) (> (car sp) (cdr sp))))   % every staff of the group is hidden here
#(define (g-bracket grob)
   (let* ((sp (span-of grob)) (w @BRACKETW@))
     (if (no-span? sp) empty-stencil
       (let* ((b (car sp)) (t (cdr sp))
              ; the hook grows out of the bar, as Finale draws it (measured on a 600 dpi print): y from the outer staff line
              (hook (lambda (y0 d) (let ((y (lambda (v) (+ y0 (* d v)))))
                 `(path 0 (moveto 0 ,(y 0) lineto 0 ,(y .82) curveto .75 ,(y .75) 1.35 ,(y 1.1) 1.77 ,(y 1.58) lineto 1.82 ,(y 1.52) curveto 1.4 ,(y .9) .95 ,(y .55) ,w ,(y .26) lineto ,w ,(y 0) closepath) round round #t))))
              (st (ly:stencil-add (ly:round-filled-box (cons 0 w) (cons (- b .02) (+ t .02)) 0)
                                  (ly:make-stencil (hook t 1) (cons 0 w) (cons t (+ t 1))) (ly:make-stencil (hook b -1) (cons 0 w) (cons (- b 1) b)))))
         (ly:make-stencil (ly:stencil-expr st) (cons 0 w) (cons (- b 1) (+ t 1)))))))
#(define brace-path '(@BRACE@))
#(define (g-brace grob)
   (let ((sp (span-of grob)))
     (if (no-span? sp) empty-stencil
       (let* ((b (car sp)) (h (- (cdr sp) b)) (w @BRACEW@)
              (pts (lambda (l) (let loop ((l l)) (if (null? l) '() (cons* (* w (car l)) (+ b (* h (cadr l))) (loop (cddr l)))))))
              (cmds (append-map (lambda (c) (case (car c) ((m) (cons 'moveto (pts (cdr c)))) ((l) (cons 'lineto (pts (cdr c)))) ((c) (cons 'curveto (pts (cdr c)))) (else '(closepath)))) brace-path)))
         (ly:make-stencil `(path 0 ,cmds round round #t) (cons 0 w) (cons b (cdr sp)))))))

%% ---- arpeggio: one wave a staff space long, as tall as the notes it rolls ----
#(define (g-arpeggio grob)
   (let* ((p (ly:grob-property grob 'positions '(-1 . 1))) (o (ly:arpeggio::print grob)) (ey (ly:stencil-extent o Y)) (b (- (car ey) 1.4)) (t (+ (cdr ey) 1.2 (assoc-get 'up (ly:grob-property grob 'details '()) 0))) (n (max 2 (inexact->exact (round (- t b))))) (u (/ (- t b) n)))
     (let loop ((i 0) (cmds '()))
       (if (< i n) (let ((y (- t (* i u))))
           (loop (1+ i) (append cmds
              (list 'moveto 0.10 y 'curveto 0.02 (- y (* .22 u)) 0.12 (- y (* .30 u)) 0.30 (- y (* .50 u)) 'curveto 0.40 (- y (* .64 u)) 0.34 (- y (* .80 u)) 0.10 (- y (* 1.02 u))
                    'curveto 0.24 (- y (* .80 u)) 0.22 (- y (* .70 u)) 0.10 (- y (* .55 u)) 'curveto -0.04 (- y (* .36 u)) -0.02 (- y (* .2 u)) 0.10 y 'closepath))))
         (let ((ar (assoc-get 'arrow (ly:grob-property grob 'details '()) #f)) (w (ly:make-stencil `(path 0.02 ,cmds round round #t) '(0 . 0.4) (cons b t))))
             (if ar (let ((y (if (< ar 0) b t))) (ly:stencil-add w (ly:make-stencil `(path 0.14 (moveto -0.35 ,(- y (* ar .9)) lineto 0.14 ,y lineto 0.63 ,(- y (* ar .9))) round round #f) '(0 . 0.4) (cons b t)))) w))))))

%% ---- a fall: short, down and to the right of its note ----
#(define (g-head-fall grob)                                              ; on a chord LilyPond drops the fall, so each head carries its own (its box stays the head's)
   (let* ((st (g-head grob)) (ex (ly:stencil-extent st X)) (x (+ (cdr ex) .5)))
     (ly:make-stencil (list 'combine-stencil (ly:stencil-expr st) `(path 0.15 (moveto ,(+ x 0.1) .25 lineto ,(+ x 1.75) -1.35) round round #f)) ex (ly:stencil-extent st Y))))
#(define (g-fall grob)
   (let* ((o (bend::print grob)) (x (car (ly:stencil-extent o X))) (y (cdr (ly:stencil-extent o Y))))
     (if @FALLLINE@
     (ly:make-stencil `(path 0.15 (moveto ,(+ x 0.1) .25 lineto ,(+ x 1.75) -1.35) round round #f) (cons x (+ x 1.8)) (cons -1.4 .3))
     (ly:make-stencil `(path 0.14 (moveto ,(+ x 0.1) ,(- y 0.1) curveto ,(+ x 0.7) ,(- y 0.15) ,(+ x 1.1) ,(- y 0.7) ,(+ x 1.25) ,(- y 1.5)) round round #f) (cons x (+ x 1.3)) (cons (- y 1.5) y)))))

%% ---- tuplet numbers in the music font ----
%% (or, with a size in points, in the bold italic of the text font)
#(define (g-tuplet grob)
   (let* ((s (ly:grob-property grob 'text)) (str (if (string? s) s (markup->string (tuplet-number::calc-denominator-text grob)))))
     (if (> @TUPLETSIZE@ 0)
         (let* ((st (grob-interpret-markup grob (make-bpsize-markup @TUPLETSIZE@ (make-normal-text-markup (make-bold-markup (make-italic-markup str)))))) (e (ly:stencil-extent st X)) (f (ly:stencil-extent st Y)))
           (ly:stencil-translate st (cons (- (interval-center e)) (- (interval-center f)))))
     (let loop ((c (string->list str)) (x 0) (acc empty-stencil))
       (if (null? c) (let ((e (ly:stencil-extent acc X)) (f (ly:stencil-extent acc Y))) (ly:stencil-translate acc (cons (- (interval-center e)) (- (interval-center f)))))
           (let ((n (string-append "tuplet" (string (car c))))) (loop (cdr c) (+ x (advance n)) (ly:stencil-add acc (ly:stencil-translate-axis (gl grob n) x X)))))))))

%% ---- hairpins: each piece from where to where the page has it, and how wide open at its ends ----
#(define (g-hairpin grob)
   (let* ((st (ly:hairpin::print grob)) (ps (assoc-get 'pieces (ly:grob-property grob 'details '()) #f)) (orig (ly:grob-original grob)) (sib (if (ly:grob? orig) (ly:spanner-broken-into orig) '())))
     (if (or (not ps) (not (ly:stencil? st)) (ly:stencil-empty? st)) st
       (let* ((k (if (pair? sib) (or (list-index (lambda (g) (eq? g grob)) sib) 0) 0)) (p (list-ref ps (min k (1- (length ps))))) (ex (ly:stencil-extent st X)) (ey (ly:stencil-extent st Y))
              (x0 (+ (car ex) (first p))) (x1 (- (cdr ex) (third p))) (y (- (interval-center ey) (second p))) (a (fourth p)) (b (fifth p)))
         (ly:make-stencil `(path @THIN@ (moveto ,x0 ,(+ y a) lineto ,x1 ,(+ y b) moveto ,x0 ,(- y a) lineto ,x1 ,(- y b)) round round #f) ex ey)))))

%% ---- a slur that runs on into the next line ends at the barline, not in the courtesy key or time ----
#(define (slur-to-barline grob)
   (let* ((cp (ly:slur::calc-control-points grob)) (r (ly:spanner-bound grob RIGHT)) (sys (ly:grob-system grob)))
     (if (or (not (eq? (grob::name r) 'NonMusicalPaperColumn)) (not (ly:grob? sys)) (null? cp)) cp
       (let* ((bs (filter (lambda (g) (and (eq? (grob::name g) 'BarLine) (ly:stencil? (ly:grob-property g 'stencil)) (eq? (ly:item-get-column g) r) (not (interval-empty? (ly:grob-extent g g X))))) (ly:grob-array->list (ly:grob-object sys 'all-elements)))))
         (if (null? bs) cp
           (let* ((edge (- (apply min (map (lambda (g) (car (ly:grob-extent g sys X))) bs)) (ly:grob-relative-coordinate grob sys X) 0.2)) (x0 (caar cp)) (x3 (car (list-ref cp 3))))
             (if (or (<= x3 edge) (<= edge x0)) cp (map (lambda (p) (cons (+ x0 (* (- (car p) x0) (/ (- edge x0) (- x3 x0)))) (cdr p))) cp))))))))

%% ---- a held word's line that runs on into the next line starts ahead of its first note ----
#(define (g-extender grob)
   (let* ((st (ly:lyric-extender::print grob)) (orig (ly:grob-original grob)) (sib (if (ly:grob? orig) (ly:spanner-broken-into orig) '())))
     (if (or (= @RESTART@ 0) (null? sib) (eq? grob (car sib)) (not (ly:stencil? st)) (ly:stencil-empty? st)) st
       (let ((x (ly:stencil-extent st X)) (y (ly:stencil-extent st Y))) (ly:round-filled-box (cons (- (car x) @RESTART@) (cdr x)) y 0)))))

%% ---- everything on a page that isn't on a staff: titles, names, boxes, bar numbers, page numbers ----
#(define-markup-command (page-furniture layout props) ()
   (let* ((n (chain-assoc-get 'page:page-number props 1)) (m (assv-ref page-texts n)))
     (ly:make-stencil (ly:stencil-expr (if m (interpret-markup layout props m) empty-stencil)) '(0 . 0) '(0 . 0))))
%% x from the left margin, y from the top of the page
#(define-markup-command (at layout props x y align arg) (number? number? number? markup?)
   (let* ((st (interpret-markup layout props arg)) (e (ly:stencil-extent st X)))
     (ly:stencil-translate st (cons (- (bps x) (if (interval-empty? e) 0 (+ (car e) (* (/ (1+ align) 2) (interval-length e))))) (- (bps y))))))
#(define-markup-command (framed layout props w h th up arg) (number? number? number? number? markup?)
   (let* ((st (interpret-markup layout props arg)) (ex (ly:stencil-extent st X)) (ey (ly:stencil-extent st Y)) (W (bps w)) (H (bps h)) (T (bps th)))
     (ly:stencil-add (ly:make-stencil `(path ,T (moveto 0 0 lineto ,W 0 lineto ,W ,H lineto 0 ,H closepath) round round #f) (cons 0 W) (cons 0 H))
                     (ly:stencil-translate st (cons (- (/ W 2) (interval-center ex)) (- (+ (/ H 2) (bps up)) (interval-center ey)))))))
#(define-markup-command (box-strip layout props w h th) (number? number? number?) (ly:make-stencil `(path ,(bps th) (moveto 0 0 lineto ,(bps w) 0 lineto ,(bps w) ,(bps h) lineto 0 ,(bps h) closepath) round round #f) (cons 0 (bps w)) (cons 0 (bps h))))
#(define-markup-command (filled-arrow layout props a b c d e f) (number? number? number? number? number? number?)
   (ly:make-stencil `(path 0 (moveto ,(bps a) ,(bps b) lineto ,(bps c) ,(bps d) lineto ,(bps e) ,(bps f) closepath) round round #t) '(0 . 0) '(0 . 0)))
#(define-markup-command (letters layout props w h d) (number? number? list?) (ly:make-stencil `(path 0 ,(map (lambda (v) (if (number? v) (bps v) v)) d) round round #t) (cons 0 (bps w)) (cons 0 (bps h))))
#(define-markup-command (pathfill layout props d) (list?) (ly:make-stencil `(path 0 ,(map (lambda (v) (if (number? v) (bps v) v)) d) round round #t) '(0 . 0) '(0 . 0)))
#(define-markup-command (pathmark layout props th d) (number? list?) (ly:make-stencil `(path ,(bps th) ,(map (lambda (v) (if (number? v) (bps v) v)) d) round round #f) '(0 . 0) '(0 . 0)))

#(set! paper-alist (cons '("page" . (cons (* @PW@ (/ 72.27 72) pt) (* @PH@ (/ 72.27 72) pt))) paper-alist))
\paper {
  #(set-paper-size "page")
  property-defaults.fonts.serif = "@SERIF@"
  property-defaults.fonts.sans = "Helvetica"
  left-margin = @X0@\bp  line-width = @WIDTH@\bp  indent = @INDENT@\bp  short-indent = 0
  top-margin = 0  bottom-margin = 0
  ragged-bottom = ##t  ragged-last-bottom = ##t  ragged-last = ##f
  first-page-number = @FIRSTPAGE@
  oddHeaderMarkup = \markup \page-furniture
  evenHeaderMarkup = \markup \page-furniture
  oddFooterMarkup = ##f  evenFooterMarkup = ##f
  top-system-spacing = #'((basic-distance . 0) (minimum-distance . 0) (padding . -1000))
  system-system-spacing = #'((basic-distance . 0) (minimum-distance . 0) (padding . -1000))
  last-bottom-spacing = #'((basic-distance . 0) (minimum-distance . 0) (padding . -1000))
}

\layout {
  \context { \Score
    \remove Bar_number_engraver  \remove Mark_engraver  \remove Metronome_mark_engraver
    \override PaperColumn.after-line-breaking = #columns-placed
    \override NonMusicalPaperColumn.after-line-breaking = #columns-placed
    \override LeftEdge.space-alist.clef = #'(extra-space . @CLEFX@)
    \override Clef.space-alist.key-signature = #'(extra-space . @CLEFKEY@)
    \override Clef.space-alist.time-signature = #'(extra-space . @CLEFTIME@)
    \override KeySignature.space-alist.time-signature = #'(extra-space . @KEYTIME@)
    \override BarLine.space-alist.key-signature = #'(extra-space . @BARKEY@)
    \override BarLine.space-alist.time-signature = #'(extra-space . @BARTIME@)
    printKeyCancellation = ##f
    autoBeaming = ##f
    melismaBusyProperties = #'(melismaBusy)
    lyricMelismaAlignment = #CENTER
    \override SpacingSpanner.common-shortest-duration = #(ly:make-moment 1/8)
    \override SystemStartBar.collapse-height = #0
    \override SystemStartBar.thickness = #1.3
    \override NoteHead.stencil = #g-head
    \override NoteHead.stem-attachment = #g-attach
    \override Accidental.stencil = #g-acc
    \override KeySignature.stencil = #g-key
    \override Clef.stencil = #g-clef
    \override ClefModifier.stencil = ##f
    \override TimeSignature.stencil = #g-time
    \override Rest.stencil = #g-rest
    \override MultiMeasureRest.stencil = #g-mmrest
    \override Flag.stencil = #g-flag
    \override Dots.stencil = #g-dots
    \override Script.stencil = #(traced g-script)
    \override BreathingSign.stencil = #(traced g-breath)
    \override DynamicText.stencil = #(traced g-dynamic)
    \override TextScript.stencil = #(traced ly:text-interface::print)
    \override Hairpin.stencil = #(traced g-hairpin)
    \override Hairpin.vertical-skylines = #(ly:make-unpure-pure-container (lambda (g) (ly:skylines-for-stencil (ly:hairpin::print g) X)) (lambda (g s e) (ly:skylines-for-stencil (make-filled-box-stencil '(0 . 2) '(-0.67 . 0.67)) X)))
    \override BendAfter.stencil = #g-fall
    \override Arpeggio.stencil = #g-arpeggio
    \override Arpeggio.padding = #0.3
    \override TupletNumber.stencil = #g-tuplet
    \override TupletNumber.avoid-slur = #'ignore
    \override TupletBracket.avoid-slur = #'ignore
    \override Slur.control-points = #slur-to-barline
    \override KeySignature.space-alist.right-edge = #'(extra-space . @KEYEND@)
    \override TimeSignature.space-alist.right-edge = #'(extra-space . @TIMEEND@)
  }
  \context { \Staff \RemoveAllEmptyStaves
    keepAliveInterfaces = #'(note-head-interface rest-interface multi-measure-interface multi-measure-rest-interface)
    \numericTimeSignature
    autoAccidentals = #'()  autoCautionaries = #'()
    extraNatural = ##f
    \override StaffSymbol.thickness = #(/ @STAFFLINE@ 0.1)
    \override StaffSymbol.ledger-line-thickness = #(cons (/ @LEDGER@ @STAFFLINE@) 0)
    \override LedgerLineSpanner.length-fraction = #@LEDGERX@
    \override BarLine.hair-thickness = #(/ @BARLINE@ @STAFFLINE@)
    \override BarLine.thick-thickness = #(/ 0.5 @STAFFLINE@)
    \override BarLine.kern = #(/ 0.4 @STAFFLINE@)
    \override Stem.thickness = #(/ @STEM@ @STAFFLINE@)
    \override Beam.beam-thickness = #0.5
    \override Beam.damping = #1
    \override Slur.line-thickness = #(/ 0.05 @STAFFLINE@)
    \override Slur.thickness = #(/ 0.2 @STAFFLINE@)
    \override Tie.line-thickness = #(/ 0.05 @STAFFLINE@)
    \override Tie.thickness = #(/ 0.2 @STAFFLINE@)
    \override Hairpin.thickness = #(/ @THIN@ @STAFFLINE@)
    \override Hairpin.height = #@HAIRPIN@
    \override TupletBracket.thickness = #(/ @THIN@ @STAFFLINE@)
    \override TupletBracket.edge-height = #'(0.75 . 0.75)
    \override BreathingSign.Y-offset = #3.4
    \override TimeSignature.break-visibility = #all-visible
  }
  \context { \ChoirStaff \override SystemStartBracket.stencil = #g-bracket  \override SystemStartBracket.padding = #@BRACKETPAD@  \override SystemStartBracket.collapse-height = #0 }
  \context { \PianoStaff \override SystemStartBrace.stencil = #g-brace  \override SystemStartBrace.padding = #@BRACEPAD@ }
  \context { \NullVoice \override NoteHead.X-extent = #(lambda (g) (ly:stencil-extent (g-head g) X)) }
  \context { \Lyrics \RemoveAllEmptyStaves
    keepAliveInterfaces = #'(lyric-syllable-interface lyric-extender-interface)
    \override VerticalAxisGroup.staff-affinity = ##f
    \override LyricText.X-offset = #lyric-hang
    \override LyricExtender.thickness = #(/ @EXTENDER@ @STAFFLINE@)
    \override LyricText.stencil = #(traced lyric-text::print)
    \override LyricExtender.stencil = #g-extender
    \override LyricExtender.minimum-length = #0
    \override LyricHyphen.minimum-distance = #0.6
    \override LyricHyphen.length = #@HYPHENLEN@
    \override LyricHyphen.thickness = #@HYPHENLINE@
    \override LyricHyphen.dash-period = #@HYPHENS@
    \override LyricSpace.minimum-distance = #0.3
  }
  \context { \Dynamics
    \override VerticalAxisGroup.staff-affinity = #CENTER
    \override VerticalAxisGroup.nonstaff-relatedstaff-spacing = #'((padding . -50))
    \override VerticalAxisGroup.nonstaff-unrelatedstaff-spacing = #'((padding . -50))
    \override Hairpin.thickness = #(/ @THIN@ @STAFFLINE@)
    \override Hairpin.height = #@HAIRPIN@
  }
}
