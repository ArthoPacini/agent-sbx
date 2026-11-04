#!/usr/bin/env python3
"""Explicit fake-file tests INSIDE full image; no mounts, credentials, network or models."""
import json,subprocess,tempfile,os
from pathlib import Path

def run(args,**kw):
    r=subprocess.run(args,capture_output=True,text=True,timeout=90,**kw)
    if r.returncode:raise RuntimeError('Controlled format command failed: '+args[0])
    return r.stdout


def main():
    assert os.name=='posix'
    from docx import Document
    from openpyxl import Workbook,load_workbook
    from pptx import Presentation
    from pypdf import PdfReader,PdfWriter
    import pdfplumber,duckdb
    from PIL import Image,ImageDraw,ImageFont
    from weasyprint import HTML
    with tempfile.TemporaryDirectory(prefix='pisb-full-fixtures-') as temporary:
        p=Path(temporary);marker='PISB DOCUMENT FIXTURE 3141'
        doc=Document();doc.add_heading('Verification',0);doc.add_paragraph(marker);doc.save(p/'sample.docx')
        assert marker in '\n'.join(x.text for x in Document(p/'sample.docx').paragraphs)
        md=run(['pandoc',str(p/'sample.docx'),'-t','markdown']);assert marker in md
        workbook=Workbook();sheet=workbook.active;sheet.append(['value','label']);sheet.append([2,'two']);sheet.append([3,'three']);sheet['A4']='=SUM(A2:A3)';workbook.save(p/'sample.xlsx')
        assert load_workbook(p/'sample.xlsx',data_only=False).active['A4'].value=='=SUM(A2:A3)'
        assert load_workbook(p/'sample.xlsx',data_only=True).active['A4'].value is None
        assert 'two' in run(['in2csv',str(p/'sample.xlsx')])
        deck=Presentation();slide=deck.slides.add_slide(deck.slide_layouts[1]);slide.shapes.title.text=marker;deck.save(p/'sample.pptx')
        assert Presentation(p/'sample.pptx').slides[0].shapes.title.text==marker
        assert marker in run(['markitdown',str(p/'sample.pptx')])
        HTML(string='<html><meta charset="utf-8"><body><h1>'+marker+'</h1><p>Ação e café — UTF-8</p></body></html>').write_pdf(p/'sample.pdf')
        text=run(['pdftotext',str(p/'sample.pdf'),'-']);assert marker in text and 'café' in text
        run(['qpdf','--check',str(p/'sample.pdf')])
        writer=PdfWriter();writer.append(str(p/'sample.pdf'));writer.append(str(p/'sample.pdf'));writer.write(str(p/'two-pages.pdf'))
        assert len(PdfReader(p/'two-pages.pdf').pages)==2
        with pdfplumber.open(p/'sample.pdf') as pdf:assert marker in pdf.pages[0].extract_text()
        run(['pdftoppm','-png','-singlefile','-scale-to','800',str(p/'sample.pdf'),str(p/'page')]);assert Image.open(p/'page.png').width>0
        image=Image.new('RGB',(1800,350),'white');draw=ImageDraw.Draw(image)
        font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',72)
        draw.text((60,90),'PISB OCR TEST 12345',font=font,fill='black');image.save(p/'scan.png');image.save(p/'scan.pdf',resolution=150)
        ocr=run(['tesseract',str(p/'scan.png'),'stdout','-l','eng','--psm','6']);assert 'OCR TEST 12345' in ocr
        run(['ocrmypdf','--quiet','--output-type','pdf','-l','eng',str(p/'scan.pdf'),str(p/'searchable.pdf')])
        assert 'OCR TEST 12345' in run(['pdftotext',str(p/'searchable.pdf'),'-'])
        languages=run(['tesseract','--list-langs']);assert 'eng' in languages and 'por' in languages
        assert duckdb.sql('SELECT SUM(x) FROM (VALUES (2),(3)) t(x)').fetchall()[0][0]==5
        run(['dot','-Tsvg','-o',str(p/'graph.svg')],input='digraph { raw -> base -> full }')
        run(['rsvg-convert',str(p/'graph.svg'),'-o',str(p/'graph.png')]);assert Image.open(p/'graph.png').width>0
        run(['ffmpeg','-v','error','-f','lavfi','-i','color=blue:s=160x90:d=0.25','-an','-c:v','mpeg4',str(p/'clip.mp4')])
        media=json.loads(run(['ffprobe','-v','quiet','-show_streams','-of','json',str(p/'clip.mp4')]))
        assert media['streams'][0]['codec_type']=='video'
        run(['magick','identify',str(p/'graph.png')])
        print(json.dumps({'result':'PASS','docxCreateReadPandoc':True,'xlsxCreateRead':True,
          'xlsxFormulaPreservedButNotCalculated':True,'pptxCreateReadMarkitdown':True,
          'htmlPdfUnicodeTextRender':True,'pdfMergeInspectExtract':True,'ocrImageAndSearchablePdf':True,
          'ocrLanguages':['eng','por'],'duckdbSql':True,'svgDiagramRender':True,'mediaCreateProbe':True,
          'libreOfficeRequired':False,'realNetworkOrModelRequests':0,'hostMounts':0},indent=2))

if __name__=='__main__':main()
