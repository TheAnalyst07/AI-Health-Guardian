import {
  Component,
  computed,
  inject,
  signal
} from '@angular/core';

import {
  HttpClient,
  HttpErrorResponse
} from '@angular/common/http';

import {
  RouterLink
} from '@angular/router';

import {
  Report
} from '../services/report';


// ============================================================
// TYPES
// ============================================================

type DocumentType = 'policy' | 'bill' | 'claim';

type CheckStatus =
  | 'matched'
  | 'review'
  | 'not_verified';


interface PolicyField {
  value: string | null;
  page: number | null;
}


interface CombinedSource {
  document: string;
  page: number;
  field?: string;
}


interface CombinedCheck {
  check: string;
  status: CheckStatus;
  message: string;
  sources: CombinedSource[];
}


interface CombinedSummary {
  hospital_bill_total: number | null;
  claimed_amount: number | null;
  approved_amount: number | null;
  deducted_amount: number | null;
  claim_status: string;
}


interface CombinedPolicyReview {
  deduction_related_findings: CombinedCheck[];
  waiting_periods_for_review: PolicyField[];
  exclusions_for_review: PolicyField[];
}


interface CombinedRequestedDocument {
  document: string;
  page: number;
  status: string;
  message: string;
}


interface CombinedReviewData {
  summary: CombinedSummary;

  document_checks: CombinedCheck[];

  policy_review: CombinedPolicyReview;

  requested_documents: CombinedRequestedDocument[];

  policy_identity_verified: boolean;

  review_items_count: number;
  not_verified_items_count: number;

  message: string;
  disclaimer: string;
}


interface CombinedDocuments {
  policy: string;
  hospital_bill: string;
  claim_letter: string;
}


interface CombinedClaimResponse {
  documents: CombinedDocuments;
  combined_review: CombinedReviewData;
}


// ============================================================
// COMPONENT
// ============================================================

@Component({
  selector: 'app-combined-review',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './combined-review.html',
  styleUrl: './combined-review.scss'
})
export class CombinedReview {

  private readonly http = inject(HttpClient);

  private readonly reportService = inject(Report);

  private readonly apiUrl =
    'http://localhost:8000';

  private readonly maxFileSize =
    10 * 1024 * 1024;


  // ==========================================================
  // FILE STATE
  // ==========================================================

  combinedPolicyFile = signal<File | null>(null);

  combinedBillFile = signal<File | null>(null);

  combinedClaimFile = signal<File | null>(null);


  // ==========================================================
  // ANALYSIS STATE
  // ==========================================================

  isAnalyzingCombined = signal(false);

  combinedMessage = signal('');

  combinedError = signal('');

  combinedData = signal<CombinedReviewData | null>(null);

  combinedDocuments = signal<CombinedDocuments | null>(null);


  // ==========================================================
  // PDF REPORT STATE
  // ==========================================================

  isDownloadingCombinedReport = signal(false);

  combinedReportError = signal('');


  // ==========================================================
  // COMPUTED RESULTS
  // ==========================================================

  combinedMatchedCount = computed(() => {

    const review = this.combinedData();

    if (!review) {
      return 0;
    }

    return review.document_checks.filter(
      check => check.status === 'matched'
    ).length;
  });


  combinedChecks = computed(() => {

    const review = this.combinedData();

    if (!review) {
      return [];
    }

    return [
      ...review.document_checks,
      ...review.policy_review.deduction_related_findings
    ];
  });


  // ==========================================================
  // PDF VALIDATION
  // ==========================================================

  private isValidPdf(file: File): boolean {

    return (
      file.name.toLowerCase().endsWith('.pdf') &&
      (!file.type || file.type === 'application/pdf') &&
      file.size > 0 &&
      file.size <= this.maxFileSize
    );
  }


  // ==========================================================
  // SELECT DOCUMENT
  // ==========================================================

  onCombinedFileSelected(
    event: Event,
    type: DocumentType
  ): void {

    if (this.isAnalyzingCombined()) {
      return;
    }

    const input = event.target as HTMLInputElement;

    const file = input.files?.[0] ?? null;

    this.clearResults();

    let selectedFile: File | null = file;

    if (file && !this.isValidPdf(file)) {

      selectedFile = null;

      input.value = '';

      this.combinedError.set(
        'Please select a valid PDF file under 10 MB.'
      );
    }

    switch (type) {

      case 'policy':
        this.combinedPolicyFile.set(selectedFile);
        break;

      case 'bill':
        this.combinedBillFile.set(selectedFile);
        break;

      case 'claim':
        this.combinedClaimFile.set(selectedFile);
        break;
    }
  }


  // ==========================================================
  // CLEAR PREVIOUS RESULTS
  // ==========================================================

  private clearResults(): void {

    this.combinedData.set(null);

    this.combinedDocuments.set(null);

    this.combinedMessage.set('');

    this.combinedError.set('');

    this.combinedReportError.set('');
  }


  // ==========================================================
  // CHECK WHETHER ANALYSIS CAN RUN
  // ==========================================================

  canAnalyzeCombined(): boolean {

    return (
      this.combinedPolicyFile() !== null &&
      this.combinedBillFile() !== null &&
      this.combinedClaimFile() !== null &&
      !this.isAnalyzingCombined() &&
      !this.isDownloadingCombinedReport()
    );
  }


  // ==========================================================
  // ANALYZE THREE DOCUMENTS
  // ==========================================================

  analyzeCombinedClaim(): void {

    const policy = this.combinedPolicyFile();

    const bill = this.combinedBillFile();

    const claim = this.combinedClaimFile();

    if (
      !policy ||
      !bill ||
      !claim ||
      !this.canAnalyzeCombined()
    ) {
      return;
    }

    const formData = new FormData();

    formData.append(
      'policy_file',
      policy,
      policy.name
    );

    formData.append(
      'hospital_bill_file',
      bill,
      bill.name
    );

    formData.append(
      'claim_file',
      claim,
      claim.name
    );

    this.isAnalyzingCombined.set(true);

    this.clearResults();

    this.combinedMessage.set(
      'Reviewing all three documents...'
    );

    this.http.post<CombinedClaimResponse>(
      `${this.apiUrl}/combined-claim/analyze`,
      formData
    ).subscribe({

      next: response => {

        this.combinedData.set(
          response.combined_review
        );

        this.combinedDocuments.set(
          response.documents
        );

        this.combinedMessage.set(
          'Combined review completed. Verify the findings against the original documents.'
        );

        this.isAnalyzingCombined.set(false);
      },

      error: (error: HttpErrorResponse) => {

        this.combinedError.set(
          this.getErrorMessage(
            error,
            'Unable to complete the combined claim review.'
          )
        );

        this.combinedMessage.set('');

        this.isAnalyzingCombined.set(false);
      }

    });
  }


  // ==========================================================
  // DISPLAY VALUES
  // ==========================================================

  displayValue(
    value: string | number | null | undefined
  ): string {

    if (
      value === null ||
      value === undefined ||
      value === ''
    ) {
      return 'Not available';
    }

    return String(value);
  }


  // ==========================================================
  // CURRENCY FORMATTING
  // ==========================================================

  formatCurrency(
    amount: number | null | undefined
  ): string {

    if (
      amount === null ||
      amount === undefined ||
      !Number.isFinite(amount)
    ) {
      return 'Not available';
    }

    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(amount);
  }


  // ==========================================================
  // STATUS LABEL
  // ==========================================================

  getCombinedStatusLabel(status: string): string {

    switch (status) {

      case 'matched':
        return 'Matched';

      case 'review':
        return 'Review Required';

      case 'not_verified':
        return 'Not Verified';

      default:
        return 'Unknown';
    }
  }


  // ==========================================================
  // DOCUMENT LABEL
  // ==========================================================

  getCombinedDocumentLabel(document: string): string {

    switch (document) {

      case 'policy':
        return 'Insurance Policy';

      case 'hospital_bill':
        return 'Hospital Bill';

      case 'claim_letter':
        return 'Claim Letter';

      default:
        return document;
    }
  }


  // ==========================================================
  // CLAIM STATUS
  // ==========================================================

  getCombinedClaimStatus(): string {

    const status =
      this.combinedData()?.summary.claim_status;

    switch (status) {

      case 'partially_approved':
        return 'Partially Approved';

      case 'approved':
        return 'Approved';

      case 'rejected':
        return 'Rejected';

      case 'pending':
        return 'Pending';

      default:
        return 'Unknown';
    }
  }


  // ==========================================================
  // ERROR HANDLING
  // ==========================================================

  private getErrorMessage(
    error: HttpErrorResponse,
    fallback: string
  ): string {

    const detail = error.error?.detail;

    if (typeof detail === 'string') {
      return detail;
    }

    if (error.status === 0) {

      return (
        'Cannot connect to the backend. ' +
        'Please check whether FastAPI is running.'
      );
    }

    if (error.status === 413) {
      return 'One of the uploaded PDFs exceeds the allowed size.';
    }

    if (error.status === 422) {

      return (
        'The documents could not be processed. ' +
        'Please verify the uploaded files.'
      );
    }

    return fallback;
  }


  // ==========================================================
  // RESET
  // ==========================================================

  resetAnalysis(): void {

    if (
      this.isAnalyzingCombined() ||
      this.isDownloadingCombinedReport()
    ) {
      return;
    }

    this.combinedPolicyFile.set(null);

    this.combinedBillFile.set(null);

    this.combinedClaimFile.set(null);

    this.clearResults();
  }


  // ==========================================================
  // DOWNLOAD COMBINED REPORT
  // ==========================================================

  downloadCombinedClaimReport(): void {

    const analysis = this.combinedData();

    if (
      !analysis ||
      this.isDownloadingCombinedReport() ||
      this.isAnalyzingCombined()
    ) {
      return;
    }

    this.isDownloadingCombinedReport.set(true);

    this.combinedReportError.set('');

    // Reuse the existing Report service.
    this.reportService.downloadReport(
      'combined_claim',
      { ...analysis }
    ).subscribe({

      next: () => {

        this.isDownloadingCombinedReport.set(false);
      },

      error: () => {

        this.combinedReportError.set(
          'Unable to download the Combined Claim Review PDF.'
        );

        this.isDownloadingCombinedReport.set(false);
      }

    });
  }

}