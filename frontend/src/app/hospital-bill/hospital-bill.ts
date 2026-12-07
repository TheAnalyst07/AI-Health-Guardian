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
// HOSPITAL BILL ANALYZER
// ============================================================


// ============================================================
// DATA MODELS
// ============================================================

interface HospitalDetails {
  hospital_name: string | null;
  bill_number: string | null;
  admission_date: string | null;
  discharge_date: string | null;
}


interface HospitalExpense {
  description: string;
  category: string;

  amount: number;
  page: number;

  service_date: string | null;

  quantity: number | null;
  unit_rate: number | null;

  calculated_amount: number | null;
  amount_difference: number | null;

  warnings: string[];
}


interface MissingInformation {
  description: string;
  page: number;
  warnings: string[];
}


interface HospitalBillAnalysis {
  hospital_details?: HospitalDetails;

  expenses: HospitalExpense[];

  calculated_total: number;

  stated_total: number | null;
  stated_total_page: number | null;

  difference: number | null;

  potential_duplicates: HospitalExpense[];

  missing_information?: MissingInformation[];

  message: string;
}


interface HospitalBillResponse {
  filename: string;
  total_pages: number;
  analysis: HospitalBillAnalysis;
}


// ============================================================
// COMPONENT
// ============================================================

@Component({
  selector: 'app-hospital-bill',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './hospital-bill.html',
  styleUrl: './hospital-bill.scss'
})
export class HospitalBill {

  private readonly http = inject(HttpClient);

  private readonly reportService = inject(Report);

  private readonly apiUrl =
    'http://localhost:8000';

  private readonly maxFileSize =
    10 * 1024 * 1024;


  // ==========================================================
  // FILE STATE
  // ==========================================================

  selectedBillFile = signal<File | null>(null);

  isAnalyzingBill = signal(false);

  billMessage = signal('');

  billError = signal('');


  // ==========================================================
  // ANALYSIS STATE
  // ==========================================================

  billData = signal<HospitalBillAnalysis | null>(null);

  analyzedFilename = signal('');


  // ==========================================================
  // REPORT STATE
  // ==========================================================

  isDownloadingBillReport = signal(false);

  billReportError = signal('');


  // ==========================================================
  // COMPUTED RESULTS
  // ==========================================================

  totalExpenses = computed(() => {
    return this.billData()?.expenses.length ?? 0;
  });


  duplicateCount = computed(() => {
    return this.billData()?.potential_duplicates.length ?? 0;
  });


  arithmeticMismatchCount = computed(() => {

    const expenses = this.billData()?.expenses ?? [];

    return expenses.filter(
      expense => this.hasArithmeticMismatch(expense)
    ).length;
  });


  missingInformationCount = computed(() => {

    return (
      this.billData()?.missing_information?.length ?? 0
    );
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
  // FILE SELECTION
  // ==========================================================

  onBillFileSelected(event: Event): void {

    if (
      this.isAnalyzingBill() ||
      this.isDownloadingBillReport()
    ) {
      return;
    }

    const input = event.target as HTMLInputElement;

    const file = input.files?.[0] ?? null;

    this.selectedBillFile.set(null);

    this.clearAnalysis();

    if (!file) {
      return;
    }

    if (!this.isValidPdf(file)) {

      this.billError.set(
        'Please select a valid PDF document under 10 MB.'
      );

      input.value = '';

      return;
    }

    this.selectedBillFile.set(file);
  }


  // ==========================================================
  // CLEAR ANALYSIS
  // ==========================================================

  private clearAnalysis(): void {

    this.billData.set(null);

    this.analyzedFilename.set('');

    this.billMessage.set('');

    this.billError.set('');

    this.billReportError.set('');
  }


  // ==========================================================
  // ANALYZE HOSPITAL BILL
  // ==========================================================

  analyzeHospitalBill(): void {

    const file = this.selectedBillFile();

    if (
      !file ||
      this.isAnalyzingBill() ||
      this.isDownloadingBillReport()
    ) {
      return;
    }

    const formData = new FormData();

    formData.append(
      'file',
      file,
      file.name
    );

    this.isAnalyzingBill.set(true);

    this.clearAnalysis();

    this.billMessage.set(
      'Analyzing hospital bill...'
    );

    this.http.post<HospitalBillResponse>(
      `${this.apiUrl}/hospital-bill/analyze`,
      formData
    ).subscribe({

      next: response => {

        // IMPORTANT FIX:
        // The backend returns the analysis inside
        // response.analysis.

        if (!response.analysis) {

          this.billError.set(
            'The server response did not contain hospital bill analysis.'
          );

          this.billMessage.set('');

          this.isAnalyzingBill.set(false);

          return;
        }

        this.billData.set(
          response.analysis
        );

        this.analyzedFilename.set(
          response.filename
        );

        this.billMessage.set(
          'Hospital bill processed. Review the analysis below.'
        );

        this.isAnalyzingBill.set(false);
      },

      error: (error: HttpErrorResponse) => {

        this.billError.set(
          this.getErrorMessage(
            error,
            'Unable to analyze the hospital bill.'
          )
        );

        this.billMessage.set('');

        this.isAnalyzingBill.set(false);
      }

    });
  }


  // ==========================================================
  // HOSPITAL DETAILS
  // ==========================================================

  getHospitalDetails(): HospitalDetails {

    return this.billData()?.hospital_details ?? {
      hospital_name: null,
      bill_number: null,
      admission_date: null,
      discharge_date: null
    };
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
  // EXPENSE IDENTITY
  // ==========================================================

  private getExpenseKey(
    expense: HospitalExpense
  ): string {

    return JSON.stringify([
      expense.description.trim().toLowerCase(),
      expense.service_date ?? null,
      expense.quantity ?? null,
      expense.unit_rate ?? null,
      expense.amount
    ]);
  }


  // ==========================================================
  // DUPLICATE DETECTION
  // ==========================================================

  isPotentialDuplicate(
    expense: HospitalExpense
  ): boolean {

    const bill = this.billData();

    if (!bill) {
      return false;
    }

    const key = this.getExpenseKey(expense);

    const duplicateExists =
      bill.potential_duplicates.some(
        item => this.getExpenseKey(item) === key
      );

    if (!duplicateExists) {
      return false;
    }

    const matchingCount =
      bill.expenses.filter(
        item => this.getExpenseKey(item) === key
      ).length;

    return matchingCount > 1;
  }


  // ==========================================================
  // ARITHMETIC MISMATCH
  // ==========================================================

  hasArithmeticMismatch(
    expense: HospitalExpense
  ): boolean {

    return (
      expense.amount_difference !== null &&
      Math.abs(expense.amount_difference) > 0.01
    );
  }


  // ==========================================================
  // MISSING INFORMATION
  // ==========================================================

  hasMissingInformation(
    expense: HospitalExpense
  ): boolean {

    return (
      expense.warnings.length > 0
    );
  }


  // ==========================================================
  // EXPENSE REVIEW
  // ==========================================================

  needsReview(
    expense: HospitalExpense
  ): boolean {

    return (
      this.isPotentialDuplicate(expense) ||
      this.hasArithmeticMismatch(expense) ||
      this.hasMissingInformation(expense)
    );
  }


  // ==========================================================
  // EXPENSE STATUS
  // ==========================================================

  getExpenseStatus(
    expense: HospitalExpense
  ): string {

    if (this.hasArithmeticMismatch(expense)) {
      return 'Amount Mismatch';
    }

    if (this.isPotentialDuplicate(expense)) {
      return 'Possible Duplicate';
    }

    if (this.hasMissingInformation(expense)) {
      return 'Missing Details';
    }

    return 'No Issue Detected';
  }


  // ==========================================================
  // REVIEW COUNTS
  // ==========================================================

  getArithmeticMismatchCount(): number {

    return this.arithmeticMismatchCount();
  }


  getMissingInformationCount(): number {

    return this.missingInformationCount();
  }


  // ==========================================================
  // FINANCIAL RECONCILIATION
  // ==========================================================

  hasTotalMismatch(): boolean {

    const difference =
      this.billData()?.difference;

    if (
      difference === null ||
      difference === undefined
    ) {
      return false;
    }

    return Math.abs(difference) > 0.01;
  }


  // ==========================================================
  // API ERROR HANDLING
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
      return 'The uploaded PDF exceeds the allowed file size.';
    }

    if (error.status === 422) {

      return (
        'The hospital bill could not be processed. ' +
        'Please verify the uploaded document.'
      );
    }

    return fallback;
  }


  // ==========================================================
  // RESET
  // ==========================================================

  resetAnalysis(): void {

    if (
      this.isAnalyzingBill() ||
      this.isDownloadingBillReport()
    ) {
      return;
    }

    this.selectedBillFile.set(null);

    this.clearAnalysis();
  }


  // ==========================================================
  // DOWNLOAD HOSPITAL BILL PDF REPORT
  // ==========================================================

  downloadHospitalBillReport(): void {

    const analysis = this.billData();

    if (
      !analysis ||
      this.isDownloadingBillReport() ||
      this.isAnalyzingBill()
    ) {
      return;
    }

    this.isDownloadingBillReport.set(true);

    this.billReportError.set('');

    // Reuse the existing Report service and payload
    // from the original working app.ts.

    this.reportService.downloadReport(
      'hospital_bill',
      { ...analysis }
    ).subscribe({

      next: () => {

        this.isDownloadingBillReport.set(false);
      },

      error: () => {

        this.billReportError.set(
          'Unable to download the hospital bill PDF report.'
        );

        this.isDownloadingBillReport.set(false);
      }

    });
  }

}