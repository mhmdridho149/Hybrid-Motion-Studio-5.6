import json, sys, tempfile, unittest
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(ENGINE))
import voice_marker as vm


def srt_of(rows):
    def stamp(t):
        ms=round(t*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
        return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'
    return '\n\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{text}' for i,(a,b,text) in enumerate(rows))+'\n'


class VoiceMarkerTests(unittest.TestCase):
    def make_srt(self, td, rows):
        p=Path(td)/'sub.srt'; p.write_text(srt_of(rows),encoding='utf-8'); return p

    def test_full_cycle_with_delete_and_aliases(self):
        rows=[
            (1.0,1.2,'skill'),(1.2,1.6,'mulai'),(7,8,'narasi pertama'),
            (15,15.2,'skill'),(15.2,15.5,'potong'),
            (20,20.2,'skil'),(20.2,20.5,'mulai'),(26,27,'take salah'),
            (30,30.2,'skill'),(30.2,30.5,'hapus'),
            (35,35.2,'skill'),(35.2,35.5,'start'),(42,43,'narasi ketiga'),
            (52,52.2,'skill'),(52.2,52.5,'cut')]
        with tempfile.TemporaryDirectory() as td:
            p=self.make_srt(td,rows)
            r=vm.analyze(p,60)
            self.assertTrue(r['has_markers'])
            self.assertEqual(len(r['keep']),2)
            self.assertAlmostEqual(r['keep'][0][0],6.6) # ceil to frame
            self.assertAlmostEqual(r['keep'][0][1],10.0)
            self.assertAlmostEqual(r['keep'][1][0],40.5,places=3)
            self.assertAlmostEqual(r['keep'][1][1],47.0)
            self.assertTrue(any(x['aksi']=='segmen_dihapus' for x in r['history']))
            self.assertEqual(len(r['events']),6)
            src, final=vm.write_outputs(r,Path(td),p)
            final_text=final.read_text(encoding='utf-8')
            self.assertNotIn('skill',final_text.lower())
            self.assertNotIn('skil',final_text.lower())
            self.assertNotIn('take salah',final_text)
            self.assertIn('narasi pertama',final_text)
            self.assertIn('narasi ketiga',final_text)

    def test_word_json_overrides_cue_level_times(self):
        rows=[(1.0,2.2,'skill mulai'),(8,9,'narasi'),(15,16,'skill potong')]
        with tempfile.TemporaryDirectory() as td:
            p=self.make_srt(td,rows)
            words=[]
            for word,a,b in [('skill',1.0,1.2),('mulai',1.2,1.5),('narasi',8,9),('skill',15,15.2),('potong',15.2,15.5)]:
                words.append({'word':word,'start':a,'end':b})
            p.with_suffix('.words.json').write_text(json.dumps(words),encoding='utf-8')
            r=vm.analyze(p,30)
            self.assertEqual(r['precision'],'word-level .words.json')
            self.assertAlmostEqual(r['keep'][0][0],6.5)
            self.assertAlmostEqual(r['keep'][0][1],10.0)

    def test_multiword_cue_fallback_and_srt_cleaning(self):
        rows=[(1.0,2.0,'skill mulai'),(8,9,'ucapan yang sah'),(15,16,'skill potong')]
        with tempfile.TemporaryDirectory() as td:
            p=self.make_srt(td,rows)
            r=vm.analyze(p,25)
            self.assertEqual(r['precision'],'cue-level SRT')
            self.assertTrue(any('beberapa kata per cue' in x for x in r['warnings']))
            self.assertAlmostEqual(r['keep'][0][0],7.0)
            self.assertAlmostEqual(r['keep'][0][1],10.0)
            _, final=vm.write_outputs(r,Path(td),p)
            self.assertNotIn('skill',final.read_text(encoding='utf-8').lower())

    def test_invalid_unclosed_recording_fails_safe(self):
        rows=[(1,1.2,'skill'),(1.2,1.4,'mulai'),(7,8,'narasi')]
        with tempfile.TemporaryDirectory() as td:
            p=self.make_srt(td,rows)
            with self.assertRaises(ValueError): vm.analyze(p,20)


    def test_skil_start_and_jeda_aliases(self):
        rows=[(1,1.1,'skil'),(1.1,1.4,'start'),(8,8.5,'kalimat'),(15,15.2,'skill'),(15.2,15.5,'jeda')]
        with tempfile.TemporaryDirectory() as td:
            p=self.make_srt(td,rows)
            r=vm.analyze(p,25)
            self.assertEqual(len(r['keep']),1)
            self.assertAlmostEqual(r['keep'][0][0],6.4)
            self.assertAlmostEqual(r['keep'][0][1],10.0)


    def test_every_start_cut_alias_combination(self):
        start_aliases = [('skill', 'mulai'), ('skil', 'mulai'), ('skill', 'start'), ('skil', 'start')]
        cut_aliases = [('skill', 'potong'), ('skil', 'potong'), ('skill', 'cut'), ('skil', 'cut'), ('skill', 'jeda'), ('skil', 'jeda')]
        with tempfile.TemporaryDirectory() as td:
            for si, (prefix, verb) in enumerate(start_aliases):
                for ci, (cut_prefix, cut_verb) in enumerate(cut_aliases):
                    rows=[(1,1.1,prefix),(1.1,1.4,verb),(8,8.5,'narasi'),
                          (15,15.2,cut_prefix),(15.2,15.5,cut_verb)]
                    p=Path(td)/f'alias-{si}-{ci}.srt'; p.write_text(srt_of(rows),encoding='utf-8')
                    r=vm.analyze(p,25)
                    self.assertEqual(len(r['keep']),1, f'{prefix} {verb} + {cut_prefix} {cut_verb}')
                    self.assertAlmostEqual(r['keep'][0][0],6.4)
                    self.assertAlmostEqual(r['keep'][0][1],10.0)

    def test_cue_crossing_clip_edge_is_dropped_without_word_times(self):
        rows=[(1,1.2,'skill'),(1.2,1.5,'mulai'),(9.5,10.5,'kalimat melewati batas'),(15,15.2,'skill'),(15.2,15.5,'potong')]
        with tempfile.TemporaryDirectory() as td:
            p=self.make_srt(td,rows)
            r=vm.analyze(p,25)
            _, final=vm.write_outputs(r,Path(td),p)
            self.assertNotIn('melewati batas',final.read_text(encoding='utf-8'))
            self.assertTrue(any('melintasi batas klip' in w for w in r['warnings']))

    def test_nonconsecutive_words_are_not_markers(self):
        rows=[(1,1.1,'skill'),(2,2.1,'nanti'),(4,4.1,'mulai')]
        with tempfile.TemporaryDirectory() as td:
            p=self.make_srt(td,rows)
            r=vm.analyze(p,10)
            self.assertFalse(r['has_markers'])

    def test_plan_uses_complement_cuts_and_clips_scenes(self):
        rows=[(1,1.2,'skill'),(1.2,1.4,'mulai'),(15,15.2,'skill'),(15.2,15.4,'potong')]
        with tempfile.TemporaryDirectory() as td:
            p=self.make_srt(td,rows)
            r=vm.analyze(p,30)
            plan={'durasi':30,'potong':[],'adegan':[{'id':1,'mulai':0,'selesai':12,'komposisi':'aroll'}]}
            derived=vm.apply_to_plan(plan,r)
            self.assertEqual(derived['potong'][0][0],0)
            self.assertGreater(len(derived['potong']),0)
            self.assertAlmostEqual(derived['adegan'][0]['mulai'],6.4)
            self.assertAlmostEqual(derived['adegan'][0]['selesai'],10)
            self.assertEqual(plan['potong'],[]) # original is untouched

if __name__=='__main__': unittest.main(verbosity=2)
