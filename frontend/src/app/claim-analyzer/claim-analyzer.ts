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
// AI HEALTH GUARDIAN
// INSURANCE CLAIM ANALYZER
// ============================================================


// ============================================================
// DATA MODELS
// ============================================================

interface ClaimField {
  value: string | number | null;
  page: number | null;
}


interface ClaimInformation {
  claim_number: ClaimField;
  policy_number: ClaimField;
  insurance_company: ClaimField;
  claim_status: ClaimField;
  claim_amount: ClaimField;
  approved_amount: ClaimField;
  deducted_amount: ClaimField;
  rejection_reason: ClaimField;
  decision_date: ClaimField;
}


interface ClaimFinancialSummary {
  claimed_amount: number | null;
  approved_amount: number | null;
  stated_deduction: number | null;
  calculated_difference: number | null;
  deduction_breakdown_total: number | null;
  reconciliation_difference: number | null;
  breakdown_difference: number | null;
}


interface ClaimDeduction {
  reason: string;
  amount: number;
  page: number;
}


interface RequestedDocument {
  document: string;
  page: number;
}


interface ClaimAnalysis {
  claim_information: ClaimInformation;
  normalized_claim_status: string;
  financial_summary: ClaimFinancialSummary;
  deductions: ClaimDeduction[];
  requested_documents: RequestedDocument[];
  warnings: string[];
  clarification_questions: string[];
  message: string;
}


interface ClaimAnalysisResponse {
  filename: string;
  total_pages: number;
  analysis: ClaimAnalysis;
}


interface ClaimDisplayField {
  label: string;
  data: ClaimField;
}


// ============================================================
// COMPONENT
// ============================================================

@Component({
  selector: 'app-claim-analyzer',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './claim-analyzer.html',
  styleUrl: './claim-analyzer.scss'
})
export class ClaimAnalyzer {

  private readonly http = inject(HttpClient);

  private readonly reportService = inject(Report);

  private readonly apiUrl =
    'http://localhost:8000';

  private readonly maxFileSize =
    10 * 1024 * 1024;


  // ==========================================================
  // FILE STATE
  // ==========================================================

  selectedClaimFile = signal<File | null>(null);

  isAnalyzingClaim = signal(false);

  claimMessage = signal('');

  claimError = signal('');


  // ==========================================================
  // ANALYSIS STATE
  // ==========================================================

  claimData = signal<ClaimAnalysis | null>(null);

  analyzedFilename = signal('');


  // ==========================================================
  // REPORT STATE
  // ==========================================================

  isDownloadingClaimReport = signal(false);

  claimReportError = signal('');


  // ==========================================================
  // COMPUTED CLAIM FIELDS
  // ==========================================================

  claimFields = computed<ClaimDisplayField[]>(() => {

    const claim = this.claimData();

    if (!claim) {
      return [];
    }

    const info = claim.claim_information;

    return [
      {
        label: 'Claim Number',
        data: info.claim_number
      },
      {
        label: 'Policy Number',
        data: info.policy_number
      },
      {
        label: 'Insurance Company',
        data: info.insurance_company
      },
      {
        label: 'Claim Status',
        data: info.claim_status
      },
      {
        label: 'Decision Date',
        data: info.decision_date
      }
    ];
  });


  // ==========================================================
  // COMPUTED SUMMARY
  // ==========================================================

  deductionCount = computed(() => {
    return this.claimData()?.deductions.length ?? 0;
  });


  requestedDocumentCount = computed(() => {
    return this.claimData()?.requested_documents.length ?? 0;
  });


  warningCount = computed(() => {
    return this.claimData()?.warnings.length ?? 0;
  });


  clarificationQuestionCount = computed(() => {
    return this.claimData()?.clarification_questions.length ?? 0;
  });


  // ==========================================================
  // FILE VALIDATION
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
  // SELECT CLAIM FILE
  // ==========================================================

  onClaimFileSelected(event: Event): void {

    const input = event.target as HTMLInputElement;

    const file = input.files?.[0] ?? null;

    this.selectedClaimFile.set(null);

    this.clearAnalysis();

    if (!file) {
      return;
    }

    if (!this.isValidPdf(file)) {

      this.claimError.set(
        'Please select a valid PDF document under 10 MB.'
      );

      input.value = '';

      return;
    }

    this.selectedClaimFile.set(file);
  }


  // ==========================================================
  // CLEAR ANALYSIS
  // ==========================================================

  private clearAnalysis(): void {

    this.claimData.set(null);

    this.analyzedFilename.set('');

    this.claimMessage.set('');

    this.claimError.set('');

    this.claimReportError.set('');
  }


  // ==========================================================
  // ANALYZE INSURANCE CLAIM
  // ==========================================================

  analyzeClaim(): void {

    const file = this.selectedClaimFile();

    if (
      !file ||
      this.isAnalyzingClaim() ||
      this.isDownloadingClaimReport()
    ) {
      return;
    }

    const formData = new FormData();

    formData.append(
      'file',
      file,
      file.name
    );

    this.isAnalyzingClaim.set(true);

    this.clearAnalysis();

    this.claimMessage.set(
      'Analyzing insurance claim...'
    );

    this.http.post<ClaimAnalysisResponse>(
      `${this.apiUrl}/claim/analyze`,
      formData
    ).subscribe({

      next: response => {

        this.claimData.set(
          response.analysis
        );

        this.analyzedFilename.set(
          response.filename
        );

        this.claimMessage.set(
          'Claim document analyzed. Review the findings below.'
        );

        this.isAnalyzingClaim.set(false);
      },

      error: (error: HttpErrorResponse) => {

        this.claimError.set(
          this.getErrorMessage(
            error,
            'Unable to analyze the claim document.'
          )
        );

        this.claimMessage.set('');

        this.isAnalyzingClaim.set(false);
      }
    });
  }


  // ==========================================================
  // CLAIM STATUS
  // ==========================================================

  getClaimStatusLabel(): string {

    const status =
      this.claimData()?.normalized_claim_status;

    switch (status) {

      case 'approved':
        return 'Approved';

      case 'partially_approved':
        return 'Partially Approved';

      case 'rejected':
        return 'Rejected';

      case 'pending':
        return 'Pending';

      default:
        return 'Unknown';
    }
  }


  // ==========================================================
  // FINANCIAL RECONCILIATION
  // ==========================================================

  hasClaimReconciliationIssue(): boolean {

    const summary =
      this.claimData()?.financial_summary;

    if (!summary) {
      return false;
    }

    return (
      (
        summary.reconciliation_difference !== null &&
        Math.abs(
          summary.reconciliation_difference
        ) > 0.01
      ) ||
      (
        summary.breakdown_difference !== null &&
        Math.abs(
          summary.breakdown_difference
        ) > 0.01
      )
    );
  }


  // ==========================================================
  // FINANCIAL RECONCILIATION STATUS
  // ==========================================================

  getReconciliationStatus(): string {

    const summary =
      this.claimData()?.financial_summary;

    if (!summary) {
      return 'Not Available';
    }

    if (this.hasClaimReconciliationIssue()) {
      return 'Review Required';
    }

    if (
      summary.reconciliation_difference !== null &&
      summary.breakdown_difference !== null
    ) {
      return 'Reconciled';
    }

    return 'Incomplete';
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
      return 'Not provided';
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
  // SOURCE PAGE
  // ==========================================================

  getSourceLabel(
    page: number | null
  ): string {

    if (page === null) {
      return 'Source unavailable';
    }

    return `Page ${page}`;
  }


  // ==========================================================
  // RESET
  // ==========================================================

  resetAnalysis(): void {

    if (
      this.isAnalyzingClaim() ||
      this.isDownloadingClaimReport()
    ) {
      return;
    }

    this.selectedClaimFile.set(null);

    this.clearAnalysis();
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
      return 'The uploaded PDF exceeds the allowed size.';
    }

    if (error.status === 422) {

      return (
        'The claim document could not be processed. ' +
        'Please check the uploaded PDF.'
      );
    }

    return fallback;
  }


  // ==========================================================
  // PDF REPORT DOWNLOAD
  // ==========================================================

  downloadInsuranceClaimReport(): void {

    const analysis = this.claimData();

    if (
      !analysis ||
      this.isDownloadingClaimReport() ||
      this.isAnalyzingClaim()
    ) {
      return;
    }

    this.isDownloadingClaimReport.set(true);

    this.claimReportError.set('');

    // Reuse the existing, tested Report service.
    this.reportService.downloadReport(
      'claim',
      { ...analysis }
    ).subscribe({

      next: () => {

        this.isDownloadingClaimReport.set(false);
      },

      error: () => {

        this.claimReportError.set(
          'Unable to download the insurance claim PDF report.'
        );

        this.isDownloadingClaimReport.set(false);
      }
    });
  }

}