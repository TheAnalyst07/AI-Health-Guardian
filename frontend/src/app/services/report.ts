import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, map } from 'rxjs';

export type ReportType =
  | 'hospital_bill'
  | 'claim'
  | 'combined_claim'
  | 'claim_readiness';

@Injectable({
  providedIn: 'root'
})
export class Report {

  private readonly http = inject(HttpClient);

  private readonly apiUrl =
    'http://localhost:8000/reports/generate';

  // ==========================================
  // GENERATE PDF REPORT
  // ==========================================

  generateReport(
    reportType: ReportType,
    analysis: Record<string, unknown>
  ): Observable<Blob> {

    return this.http.post(
      this.apiUrl,
      {
        report_type: reportType,
        analysis: analysis
      },
      {
        responseType: 'blob'
      }
    ).pipe(
      map(blob => {
        if (blob.type !== 'application/pdf') {
          throw new Error(
            'Server did not return a valid PDF response.'
          );
        }

        return blob;
      })
    );
  }

  // ==========================================
  // DOWNLOAD PDF
  // ==========================================

  downloadReport(
    reportType: ReportType,
    analysis: Record<string, unknown>
  ): Observable<void> {

    return this.generateReport(
      reportType,
      analysis
    ).pipe(
      map(blob => {

        const url = URL.createObjectURL(blob);

        const link = document.createElement('a');

        link.href = url;

        link.download =
          `AI_Health_Guardian_${reportType}_report.pdf`;

        document.body.appendChild(link);

        link.click();

        document.body.removeChild(link);

        // Allow the browser to start downloading
        // before releasing the temporary URL.
        setTimeout(() => {
          URL.revokeObjectURL(url);
        }, 1000);

      })
    );
  }
}